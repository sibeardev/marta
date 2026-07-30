"""Unit tests for Ollama HTTP client."""

from __future__ import annotations

from collections.abc import AsyncIterator
from unittest.mock import patch

import httpx
import pytest

from marta_llm.ollama_client import (
    OllamaModelNotFoundError,
    OllamaUnavailableError,
    chat_stream,
    check_health,
)


class _FakeStreamResponse:
    def __init__(
        self,
        *,
        status_code: int = 200,
        lines: list[str] | None = None,
        body: bytes = b"",
    ) -> None:
        self.status_code = status_code
        self._lines = lines or []
        self._body = body
        self.request = httpx.Request("POST", "http://ollama/api/chat")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=self.request,
                response=httpx.Response(self.status_code, request=self.request),
            )

    async def aread(self) -> bytes:
        return self._body

    async def aiter_lines(self) -> AsyncIterator[str]:
        for line in self._lines:
            yield line

    async def __aenter__(self) -> _FakeStreamResponse:
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None


class _FakeClient:
    def __init__(
        self,
        *,
        stream_response: _FakeStreamResponse | None = None,
        get_response: httpx.Response | None = None,
        connect_error: Exception | None = None,
    ) -> None:
        self._stream_response = stream_response
        self._get_response = get_response
        self._connect_error = connect_error

    async def __aenter__(self) -> _FakeClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    def stream(self, *_args: object, **_kwargs: object) -> _FakeStreamResponse:
        if self._connect_error is not None:
            raise self._connect_error
        assert self._stream_response is not None
        return self._stream_response

    async def get(self, *_args: object, **_kwargs: object) -> httpx.Response:
        if self._connect_error is not None:
            raise self._connect_error
        assert self._get_response is not None
        return self._get_response


@pytest.mark.asyncio
async def test_chat_stream_yields_message_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("marta_llm.ollama_client.settings.ollama_model", "qwen2.5:7b")
    response = _FakeStreamResponse(
        lines=[
            '{"message":{"role":"assistant","content":"Hel"},"done":false}',
            '{"message":{"role":"assistant","content":"lo"},"done":false}',
            '{"message":{"role":"assistant","content":""},"done":true}',
            "not-json",
        ]
    )

    with patch(
        "marta_llm.ollama_client._client",
        return_value=_FakeClient(stream_response=response),
    ):
        tokens = [
            token
            async for token in chat_stream(
                [{"role": "user", "content": "hi"}],
            )
        ]

    assert tokens == ["Hel", "lo"]


@pytest.mark.asyncio
async def test_chat_stream_raises_model_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("marta_llm.ollama_client.settings.ollama_model", "missing:7b")
    response = _FakeStreamResponse(
        status_code=404,
        body=b'{"error":"model not found"}',
    )

    with (
        patch(
            "marta_llm.ollama_client._client",
            return_value=_FakeClient(stream_response=response),
        ),
        pytest.raises(OllamaModelNotFoundError, match="missing:7b"),
    ):
        async for _ in chat_stream([{"role": "user", "content": "hi"}]):
            pass


@pytest.mark.asyncio
async def test_chat_stream_raises_unavailable_on_connect_error() -> None:
    with (
        patch(
            "marta_llm.ollama_client._client",
            return_value=_FakeClient(connect_error=httpx.ConnectError("boom")),
        ),
        pytest.raises(OllamaUnavailableError, match="unavailable"),
    ):
        async for _ in chat_stream([{"role": "user", "content": "hi"}]):
            pass


@pytest.mark.asyncio
async def test_chat_stream_raises_unavailable_on_timeout() -> None:
    with (
        patch(
            "marta_llm.ollama_client._client",
            return_value=_FakeClient(connect_error=httpx.TimeoutException("slow")),
        ),
        pytest.raises(OllamaUnavailableError, match="unavailable"),
    ):
        async for _ in chat_stream([{"role": "user", "content": "hi"}]):
            pass


@pytest.mark.asyncio
async def test_check_health_reports_model_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("marta_llm.ollama_client.settings.ollama_model", "qwen2.5:7b")
    response = httpx.Response(
        200,
        json={"models": [{"name": "qwen2.5:7b"}, {"name": "llama3.2:3b"}]},
        request=httpx.Request("GET", "http://ollama/api/tags"),
    )

    with patch(
        "marta_llm.ollama_client._client",
        return_value=_FakeClient(get_response=response),
    ):
        health = await check_health()

    assert health == {
        "ollama_reachable": True,
        "model_available": True,
        "model": "qwen2.5:7b",
    }


@pytest.mark.asyncio
async def test_check_health_reports_unreachable() -> None:
    with patch(
        "marta_llm.ollama_client._client",
        return_value=_FakeClient(connect_error=httpx.ConnectError("down")),
    ):
        health = await check_health()

    assert health["ollama_reachable"] is False
    assert health["model_available"] is False
