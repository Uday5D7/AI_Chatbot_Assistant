"""
AI provider integration layer.

Design goal: the rest of the app (routers) never talks to a specific
provider's SDK directly. It calls `stream_chat_completion(...)` here,
and this module decides which provider to hit based on the requested
model name, then yields text chunks as they arrive (for SSE streaming).

Currently wired for real: OpenAI-compatible chat completion streaming.
Anthropic/Gemini/Ollama/HuggingFace are stubbed with clear TODOs so you
can drop in the same pattern per-provider without restructuring anything.
"""
from typing import AsyncGenerator, Optional

from openai import AsyncOpenAI

from app.config import get_settings

settings = get_settings()

_openai_client: Optional[AsyncOpenAI] = None


def _get_openai_client() -> AsyncOpenAI:
    global _openai_client
    if _openai_client is None:
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Add it to backend/.env to enable this model."
            )
        _openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _openai_client


# Maps the model name the frontend sends -> which provider handles it.
# Extend this as you wire up more providers.
MODEL_PROVIDER_MAP = {
    "gpt-4o-mini": "openai",
    "gpt-4o": "openai",
    "gpt-4-turbo": "openai",
    # "claude-sonnet-4-6": "anthropic",   # TODO: implement _stream_anthropic
    # "gemini-1.5-pro": "gemini",         # TODO: implement _stream_gemini
    # "llama3": "ollama",                 # TODO: implement _stream_ollama (local, no API key needed)
}


# How many most-recent messages to send as context. Sending the entire
# history on every turn is the single biggest cause of growing latency in
# a long chat — more input tokens means more time before the model can
# start replying. 20 messages (~10 turns) keeps context useful without
# that slowdown; raise it only if you need longer-range memory and are
# OK trading speed for it.
MAX_HISTORY_MESSAGES = 20


async def stream_chat_completion(
    messages: list[dict], model: str = "gpt-4o-mini"
) -> AsyncGenerator[str, None]:
    """
    messages: list of {"role": "user"|"assistant"|"system", "content": str}
    Yields text chunks as the model generates them.
    """
    if len(messages) > MAX_HISTORY_MESSAGES:
        messages = messages[-MAX_HISTORY_MESSAGES:]

    provider = MODEL_PROVIDER_MAP.get(model)

    if provider == "openai":
        async for chunk in _stream_openai(messages, model):
            yield chunk
    else:
        # Graceful fallback so the UI has something to show even before
        # you've added a real API key / provider — never silently hangs.
        yield (
            f"[No live provider configured for model '{model}'. "
            "Add OPENAI_API_KEY to backend/.env, or implement this model's "
            "provider in app/services/ai_service.py.]"
        )


async def _stream_openai(messages: list[dict], model: str) -> AsyncGenerator[str, None]:
    client = _get_openai_client()
    stream = await client.chat.completions.create(
        model=model,
        messages=messages,
        stream=True,
        temperature=0.7,
        max_tokens=1024,  # keeps replies from running long and feeling slow; raise if you need longer answers
    )
    async for event in stream:
        delta = event.choices[0].delta.content if event.choices else None
        if delta:
            yield delta


# ---------------------------------------------------------------------------
# TODO templates for the other providers listed in the spec. Each should
# follow the same shape: async generator yielding str chunks.
#
# async def _stream_anthropic(messages, model) -> AsyncGenerator[str, None]:
#     from anthropic import AsyncAnthropic
#     client = AsyncAnthropic(api_key=settings.anthropic_api_key)
#     async with client.messages.stream(
#         model=model, max_tokens=1024, messages=messages,
#     ) as stream:
#         async for text in stream.text_stream:
#             yield text
#
# async def _stream_gemini(messages, model) -> AsyncGenerator[str, None]:
#     # google-generativeai SDK, generate_content(..., stream=True)
#     ...
#
# async def _stream_ollama(messages, model) -> AsyncGenerator[str, None]:
#     # httpx POST to http://localhost:11434/api/chat with stream=True,
#     # parse newline-delimited JSON chunks
#     ...
# ---------------------------------------------------------------------------
