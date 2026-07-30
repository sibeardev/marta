"""HTTP client for llm-service SSE chat."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator

import httpx

from marta_contracts.chat import ChatStreamEvent, ChatStreamRequest
from marta_core.settings import settings

logger = logging.getLogger(__name__)


class LLMServiceError(Exception):
    """Base error for llm-service client failures."""


class LLMServiceUnavailableError(LLMServiceError):
    """llm-service is unreachable or returned an HTTP error."""


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.llm_service_url.rstrip("/"),
        timeout=httpx.Timeout(settings.ollama_timeout_seconds),
    )


async def stream_chat(
    request: ChatStreamRequest,
) -> AsyncIterator[ChatStreamEvent]:
    """Proxy SSE events from llm-service ``POST /chat/stream``."""
    payload = request.model_dump(mode="json")

    try:
        async with (
            _client() as client,
            client.stream(
                "POST",
                "/chat/stream",
                json=payload,
                headers={"Accept": "text/event-stream"},
            ) as response,
        ):
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                body = (await response.aread()).decode("utf-8", errors="replace")
                raise LLMServiceUnavailableError(
                    f"llm-service returned HTTP {response.status_code}: {body}"
                ) from exc

            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line.removeprefix("data:").strip()
                if not raw:
                    continue
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    logger.warning("Skipping invalid SSE data from llm-service: %s", line)
                    continue
                yield ChatStreamEvent.model_validate(data)
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        raise LLMServiceUnavailableError(
            f"llm-service is unavailable at {settings.llm_service_url}"
        ) from exc
