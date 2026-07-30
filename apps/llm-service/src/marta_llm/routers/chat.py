"""Chat endpoints for LLM service."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.sse import EventSourceResponse

from marta_contracts.chat import ChatStreamEvent, ChatStreamRequest
from marta_llm.metrics import LLM_TOKENS
from marta_llm.ollama_client import OllamaError
from marta_llm.ollama_client import chat_stream as stream_from_ollama
from marta_llm.prompts import build_messages

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


@router.post("/chat/stream", response_class=EventSourceResponse)
async def chat_stream(
    body: ChatStreamRequest,
    request: Request,
) -> AsyncIterator[ChatStreamEvent]:
    """Stream RAG chat tokens from Ollama as SSE events.

    Empty ``context`` is allowed (no-RAG debug mode): prompt tells the model
    to reply with a no-documents disclaimer.
    """
    messages = build_messages(
        message=body.message,
        history=body.history,
        context=body.context,
    )

    yield ChatStreamEvent(type="citation", citations=list(body.context))

    try:
        async for token in stream_from_ollama(messages):
            LLM_TOKENS.inc()
            yield ChatStreamEvent(type="token", content=token)
            if await request.is_disconnected():
                logger.info("Client disconnected; cancelling Ollama stream")
                break
        else:
            yield ChatStreamEvent(type="done")
    except OllamaError as exc:
        yield ChatStreamEvent(type="error", content=str(exc))
