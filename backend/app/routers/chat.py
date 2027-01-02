"""
Chat endpoints:
  - list/create/rename/delete/pin chats
  - list messages in a chat
  - POST a message and stream back the assistant's reply (SSE)

Multi-turn memory: each request loads the chat's prior messages from
MongoDB and sends recent history to the model (capped in ai_service.py
to keep latency from growing as a chat gets long), so context carries
across turns without the client needing to resend it.
"""
import asyncio
import json
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.database import get_db
from app.models.chat import ChatCreate, ChatRename, ChatOut, MessageCreate, MessageOut
from app.routers.deps import get_current_user
from app.services.ai_service import (
    MAX_HISTORY_MESSAGES,
    MODEL_PROVIDER_MAP,
    stream_chat_completion,
)

DEFAULT_MODEL = "gemini-helium"

router = APIRouter(prefix="/api/chats", tags=["chats"])


def _resolve_model(model_name: str | None) -> str:
    if model_name and model_name in MODEL_PROVIDER_MAP:
        return model_name
    return DEFAULT_MODEL


def _chat_doc_to_out(doc: dict) -> ChatOut:
    return ChatOut(
        id=str(doc["_id"]),
        title=doc["title"],
        pinned=doc.get("pinned", False),
        model=_resolve_model(doc.get("model")),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def _msg_doc_to_out(doc: dict) -> MessageOut:
    return MessageOut(
        id=str(doc["_id"]),
        chat_id=str(doc["chat_id"]),
        role=doc["role"],
        content=doc["content"],
        created_at=doc["created_at"],
    )


async def _get_owned_chat(chat_id: str, user_id: str) -> dict:
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(status_code=404, detail="Chat not found.")
    db = get_db()
    doc = await db.chats.find_one({"_id": ObjectId(chat_id), "user_id": ObjectId(user_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Chat not found.")
    return doc


@router.get("", response_model=list[ChatOut])
async def list_chats(current_user=Depends(get_current_user)):
    db = get_db()
    cursor = db.chats.find({"user_id": ObjectId(current_user.id)}).sort(
        [("pinned", -1), ("updated_at", -1)]
    )
    return [_chat_doc_to_out(doc) async for doc in cursor]


@router.post("", response_model=ChatOut, status_code=201)
async def create_chat(payload: ChatCreate, current_user=Depends(get_current_user)):
    db = get_db()
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": ObjectId(current_user.id),
        "title": payload.title,
        "pinned": False,
        "model": "gemini-helium",
        "created_at": now,
        "updated_at": now,
    }
    result = await db.chats.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _chat_doc_to_out(doc)


@router.patch("/{chat_id}", response_model=ChatOut)
async def rename_chat(chat_id: str, payload: ChatRename, current_user=Depends(get_current_user)):
    doc = await _get_owned_chat(chat_id, current_user.id)
    db = get_db()
    await db.chats.update_one(
        {"_id": doc["_id"]},
        {"$set": {"title": payload.title, "updated_at": datetime.now(timezone.utc)}},
    )
    doc["title"] = payload.title
    return _chat_doc_to_out(doc)


@router.patch("/{chat_id}/pin", response_model=ChatOut)
async def toggle_pin(chat_id: str, current_user=Depends(get_current_user)):
    doc = await _get_owned_chat(chat_id, current_user.id)
    db = get_db()
    new_pinned = not doc.get("pinned", False)
    await db.chats.update_one({"_id": doc["_id"]}, {"$set": {"pinned": new_pinned}})
    doc["pinned"] = new_pinned
    return _chat_doc_to_out(doc)


@router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id: str, current_user=Depends(get_current_user)):
    doc = await _get_owned_chat(chat_id, current_user.id)
    db = get_db()
    await db.messages.delete_many({"chat_id": doc["_id"]})
    await db.chats.delete_one({"_id": doc["_id"]})


@router.get("/{chat_id}/messages", response_model=list[MessageOut])
async def list_messages(chat_id: str, current_user=Depends(get_current_user)):
    doc = await _get_owned_chat(chat_id, current_user.id)
    db = get_db()
    cursor = db.messages.find({"chat_id": doc["_id"]}).sort("created_at", 1)
    return [_msg_doc_to_out(m) async for m in cursor]


@router.post("/{chat_id}/messages")
async def send_message(chat_id: str, payload: MessageCreate, current_user=Depends(get_current_user)):
    """
    Saves the user's message, then streams the assistant's reply back
    as Server-Sent Events. The full reply is saved to Mongo once
    generation completes.
    """
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(status_code=404, detail="Chat not found.")
    db = get_db()
    chat_oid = ObjectId(chat_id)
    now = datetime.now(timezone.utc)

    # Fetch chat ownership/model and bounded recent history in a single DB round-trip.
    history_limit = max(MAX_HISTORY_MESSAGES - 1, 0)
    history_cursor = (
        db.messages.find(
            {"chat_id": chat_oid},
            {"_id": 0, "role": 1, "content": 1},
        )
        .sort("created_at", -1)
        .limit(history_limit)
    )
    chat_doc, prior_history_desc = await asyncio.gather(
        db.chats.find_one(
            {"_id": chat_oid, "user_id": ObjectId(current_user.id)},
            {"_id": 1, "model": 1},
        ),
        history_cursor.to_list(length=history_limit),
    )
    if not chat_doc:
        raise HTTPException(status_code=404, detail="Chat not found.")

    user_msg = {
        "chat_id": chat_oid,
        "role": "user",
        "content": payload.content,
        "created_at": now,
    }
    # Persist user message concurrently with starting the Gemini stream so
    # the DB write does not add to time-to-first-token.
    user_msg_future = asyncio.ensure_future(db.messages.insert_one(user_msg))

    history = [{"role": m["role"], "content": m["content"]} for m in reversed(prior_history_desc)]
    history.append({"role": "user", "content": payload.content})

    model = _resolve_model(payload.model or chat_doc.get("model"))

    async def event_stream():
        full_reply = ""
        try:
            async for chunk in stream_chat_completion(history, model=model):
                full_reply += chunk
                # JSON-encode chunks so newlines inside markdown/code blocks
                # never split SSE frames.
                yield f"data: {json.dumps({'text': chunk})}\n\n"
        except Exception as exc:
            # Without this, a failure mid-stream (bad/missing API key, no
            # billing, provider outage, etc.) left the UI hanging on the
            # typing indicator forever with no feedback. Now the error
            # reaches the chat as text instead.
            err_text = f"\n\n**Error contacting AI provider:** {exc}"
            yield f"data: {json.dumps({'text': err_text})}\n\n"
        finally:
            yield "event: done\ndata: [DONE]\n\n"
            # Await persistence after [DONE] is yielded so the client finishes
            # immediately while serverless runtimes still complete the writes.
            await _finalize_message(db, chat_oid, user_msg_future, full_reply)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            # Prevents reverse proxies (nginx, some PaaS load balancers) from
            # buffering the whole response before forwarding it — without
            # this, streaming can look like a single slow blocking response.
            "X-Accel-Buffering": "no",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


async def _finalize_message(db, chat_id, user_msg_future: asyncio.Future, full_reply: str):
    """Ensure user message is saved, then persist the assistant reply and bump updated_at."""
    await user_msg_future
    if full_reply:
        await db.messages.insert_one(
            {
                "chat_id": chat_id,
                "role": "assistant",
                "content": full_reply,
                "created_at": datetime.now(timezone.utc),
            }
        )
    await db.chats.update_one(
        {"_id": chat_id},
        {"$set": {"updated_at": datetime.now(timezone.utc)}},
    )
