"""Chat endpoints for LLM service."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.sse import EventSourceResponse

from marta_contracts.chat import ChatStreamEvent, ChatStreamRequest
from marta_llm.ollama_client import OllamaError
from marta_llm.ollama_client import chat_stream as stream_from_ollama
from marta_llm.prompts import build_messages

router = APIRouter(tags=["chat"])


@router.post("/chat/stream", response_class=EventSourceResponse)
async def chat_stream(request: ChatStreamRequest) -> AsyncIterator[ChatStreamEvent]:
    """Stream RAG chat tokens from Ollama as SSE events.

    Empty ``context`` is allowed (no-RAG debug mode): prompt tells the model
    to reply with a no-documents disclaimer.
    """
    messages = build_messages(
        message=request.message,
        history=request.history,
        context=request.context,
    )

    yield ChatStreamEvent(type="citation", citations=list(request.context))

    try:
        async for token in stream_from_ollama(messages):
            yield ChatStreamEvent(type="token", content=token)
        yield ChatStreamEvent(type="done")
    except OllamaError as exc:
        yield ChatStreamEvent(type="error", content=str(exc))
