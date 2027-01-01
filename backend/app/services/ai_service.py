"""
AI provider integration layer.

Design goal: the rest of the app (routers) never talks to a specific
provider's SDK directly. It calls `stream_chat_completion(...)` here,
and this module decides which provider to hit based on the requested
model name, then yields text chunks as they arrive (for SSE streaming).

Currently wired for real: Google Gemini API via the `google-genai`
Interactions API. Anthropic/Ollama/HuggingFace are stubbed with clear TODOs
so you can drop in the same pattern per-provider without restructuring
anything.
"""
from typing import AsyncGenerator, Optional

from google import genai

from app.config import get_settings

settings = get_settings()

_gemini_client: Optional[genai.Client] = None


def _get_gemini_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        if not settings.gemini_api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to backend/.env to enable this model."
            )
        _gemini_client = genai.Client(api_key=settings.gemini_api_key)
    return _gemini_client


def warmup_gemini_client() -> None:
    """Eagerly initialize the Gemini client at startup if an API key is set."""
    if settings.gemini_api_key:
        _get_gemini_client()


# Maps the model name the frontend sends -> which provider handles it.
# Extend this as you wire up more providers.
MODEL_PROVIDER_MAP = {
    "gemini-helium": "gemini",
    "gemini-4-neon": "gemini",
    "gemini-4-carbon": "gemini",
    "gemini-3.5-flash-lite": "gemini",
    # "claude-sonnet-4-6": "anthropic",   # TODO: implement _stream_anthropic
    # "llama3": "ollama",                 # TODO: implement _stream_ollama (local, no API key needed)
}

# Use minimal thinking on fast chat models to minimize time-to-first-token.
FAST_THINKING_MODELS = {"gemini-helium", "gemini-3.5-flash-lite"}


# How many most-recent messages to send as context. Sending the entire
# history on every turn is the single biggest cause of growing latency in
# a long chat — more input tokens means more time before the model can
# start replying. 20 messages (~10 turns) keeps context useful without
# that slowdown; raise it only if you need longer-range memory and are
# OK trading speed for it.
MAX_HISTORY_MESSAGES = 20


async def stream_chat_completion(
    messages: list[dict], model: str = "gemini-helium"
) -> AsyncGenerator[str, None]:
    """
    messages: list of {"role": "user"|"assistant"|"system", "content": str}
    Yields text chunks as the model generates them.
    """
    if len(messages) > MAX_HISTORY_MESSAGES:
        messages = messages[-MAX_HISTORY_MESSAGES:]

    provider = MODEL_PROVIDER_MAP.get(model)

    if provider == "gemini":
        async for chunk in _stream_gemini(messages, model):
            yield chunk
    else:
        # Graceful fallback so the UI has something to show even before
        # you've added a real API key / provider — never silently hangs.
        yield (
            f"[No live provider configured for model '{model}'. "
            "Add GEMINI_API_KEY to backend/.env, or implement this model's "
            "provider in app/services/ai_service.py.]"
        )


async def _stream_gemini(messages: list[dict], model: str) -> AsyncGenerator[str, None]:
    client = _get_gemini_client()

    system_parts: list[str] = []
    steps: list[dict] = []
    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")
        if role == "system":
            if content:
                system_parts.append(content)
        elif role == "assistant":
            steps.append({
                "type": "model_output",
                "content": [{"type": "text", "text": content}],
            })
        else:
            steps.append({
                "type": "user_input",
                "content": [{"type": "text", "text": content}],
            })

    kwargs: dict = {
        "model": model,
        "input": steps,
        "stream": True,
    }
    if model in FAST_THINKING_MODELS:
        kwargs["generation_config"] = {"thinking_level": "minimal"}
    if system_parts:
        kwargs["system_instruction"] = "\n\n".join(system_parts)

    stream = await client.aio.interactions.create(**kwargs)
    async for event in stream:
        if event.event_type == "step.delta" and getattr(event.delta, "type", None) == "text":
            if event.delta.text:
                yield event.delta.text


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
