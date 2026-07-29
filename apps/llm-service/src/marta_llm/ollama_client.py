"""Async HTTP client for Ollama chat API."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any

import httpx

from marta_core.settings import settings

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Base error for Ollama client failures."""


class OllamaUnavailableError(OllamaError):
    """Ollama is unreachable or timed out."""


class OllamaModelNotFoundError(OllamaError):
    """Requested model is not available in Ollama."""


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.ollama_url.rstrip("/"),
        timeout=httpx.Timeout(settings.ollama_timeout_seconds),
    )


def _normalize_messages(
    messages: Sequence[Mapping[str, Any]],
) -> list[dict[str, str]]:
    return [
        {"role": str(message["role"]), "content": str(message["content"])}
        for message in messages
    ]


async def chat_stream(
    messages: Sequence[Mapping[str, Any]],
    *,
    model: str | None = None,
) -> AsyncIterator[str]:
    """Stream assistant tokens from Ollama POST /api/chat."""
    selected_model = model or settings.ollama_model
    payload = {
        "model": selected_model,
        "messages": _normalize_messages(messages),
        "stream": True,
    }

    try:
        async with (
            _client() as client,
            client.stream("POST", "/api/chat", json=payload) as response,
        ):
            if response.status_code == 404:
                body = (await response.aread()).decode("utf-8", errors="replace")
                raise OllamaModelNotFoundError(
                    f"Model '{selected_model}' not found in Ollama. "
                    f"Run: make ollama-pull OLLAMA_MODEL={selected_model}. "
                    f"Details: {body}"
                )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                body = (await response.aread()).decode("utf-8", errors="replace")
                raise OllamaUnavailableError(
                    f"Ollama chat failed with HTTP {response.status_code}: {body}"
                ) from exc

            async for line in response.aiter_lines():
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    logger.warning("Skipping invalid Ollama NDJSON line: %s", line)
                    continue

                message = event.get("message") or {}
                content = message.get("content")
                if content:
                    yield content
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        raise OllamaUnavailableError(
            f"Ollama is unavailable at {settings.ollama_url}"
        ) from exc


async def check_health() -> dict[str, bool | str]:
    """Probe Ollama tags endpoint and configured model availability."""
    selected_model = settings.ollama_model
    try:
        async with _client() as client:
            response = await client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError) as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return {
            "ollama_reachable": False,
            "model_available": False,
            "model": selected_model,
        }

    models = data.get("models") or []
    names = {str(item.get("name", "")) for item in models if isinstance(item, dict)}
    model_available = selected_model in names or any(
        name.startswith(f"{selected_model}-") for name in names
    )
    return {
        "ollama_reachable": True,
        "model_available": model_available,
        "model": selected_model,
    }
