"""Chat routes — RAG orchestration and SSE proxy to llm-service."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.sse import EventSourceResponse

from marta_api.auth.deps import MemberUser
from marta_api.clients.llm_client import LLMServiceUnavailableError, stream_chat
from marta_api.services.retrieval import retrieve_context
from marta_contracts.chat import ChatRequest, ChatStreamEvent, ChatStreamRequest
from marta_core.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


def _sse_bytes(event: ChatStreamEvent) -> bytes:
    return f"data: {event.model_dump_json()}\n\n".encode()


@router.post("/stream")
async def chat_stream(
    body: ChatRequest,
    request: Request,
    _user: MemberUser,
) -> EventSourceResponse:
    """Retrieve context, then stream chat events from llm-service."""
    try:
        context = await retrieve_context(body.message)
    except Exception as exc:
        logger.exception("Retrieval failed for chat request")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Retrieval unavailable: {exc}",
        ) from exc

    llm_request = ChatStreamRequest(
        message=body.message,
        history=body.history,
        context=context,
    )

    async def event_stream() -> AsyncIterator[bytes]:
        try:
            async for event in stream_chat(llm_request):
                yield _sse_bytes(event)
                if await request.is_disconnected():
                    logger.info("Client disconnected; stopping chat proxy stream")
                    break
        except LLMServiceUnavailableError as exc:
            yield _sse_bytes(ChatStreamEvent(type="error", content=str(exc)))
        finally:
            logger.info(
                "Chat stream completed",
                extra={
                    "extra_data": {
                        "query_length": len(body.message),
                        "context_chunks": len(context),
                        "model": settings.ollama_model,
                    }
                },
            )

    return EventSourceResponse(event_stream())
