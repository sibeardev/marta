"""Unit tests for API → llm-service HTTP client."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from unittest.mock import patch

import httpx
import pytest

from marta_api.clients.llm_client import (
    LLMServiceUnavailableError,
    stream_chat,
)
from marta_contracts.chat import ChatStreamRequest, ContextChunk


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
        self.request = httpx.Request("POST", "http://llm/chat/stream")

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
        connect_error: Exception | None = None,
    ) -> None:
        self._stream_response = stream_response
        self._connect_error = connect_error
        self.last_json: object | None = None

    async def __aenter__(self) -> _FakeClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    def stream(self, *_args: object, **kwargs: object) -> _FakeStreamResponse:
        if self._connect_error is not None:
            raise self._connect_error
        self.last_json = kwargs.get("json")
        assert self._stream_response is not None
        return self._stream_response


@pytest.mark.asyncio
async def test_stream_chat_parses_sse_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "marta_api.clients.llm_client.settings.llm_service_url",
        "http://llm:8002",
    )
    document_id = uuid.uuid4()
    citation = {
        "text": "Отпуск 28 дней",
        "document_id": str(document_id),
        "document_title": "policy.pdf",
        "page_number": 1,
        "chunk_index": 0,
        "score": 0.9,
    }
    response = _FakeStreamResponse(
        lines=[
            f"data: {json.dumps({'type': 'citation', 'citations': [citation]})}",
            "",
            'data: {"type":"token","content":"Hel"}',
            "not-sse",
            'data: {"type":"token","content":"lo"}',
            "data: not-json",
            'data: {"type":"done"}',
        ]
    )
    fake_client = _FakeClient(stream_response=response)

    request = ChatStreamRequest(
        message="Что в политике?",
        context=[
            ContextChunk(
                text="Отпуск 28 дней",
                document_id=document_id,
                document_title="policy.pdf",
                page_number=1,
                chunk_index=0,
                score=0.9,
            )
        ],
    )

    with patch("marta_api.clients.llm_client._client", return_value=fake_client):
        events = [event async for event in stream_chat(request)]

    assert [event.type for event in events] == [
        "citation",
        "token",
        "token",
        "done",
    ]
    assert events[0].citations is not None
    assert events[0].citations[0].document_id == document_id
    assert events[1].content == "Hel"
    assert events[2].content == "lo"
    assert fake_client.last_json == request.model_dump(mode="json")


@pytest.mark.asyncio
async def test_stream_chat_raises_on_http_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "marta_api.clients.llm_client.settings.llm_service_url",
        "http://llm:8002",
    )
    response = _FakeStreamResponse(status_code=503, body=b"down")

    with (
        patch(
            "marta_api.clients.llm_client._client",
            return_value=_FakeClient(stream_response=response),
        ),
        pytest.raises(LLMServiceUnavailableError, match="HTTP 503"),
    ):
        async for _ in stream_chat(ChatStreamRequest(message="ping")):
            pass


@pytest.mark.asyncio
async def test_stream_chat_raises_on_connect_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "marta_api.clients.llm_client.settings.llm_service_url",
        "http://llm:8002",
    )

    with (
        patch(
            "marta_api.clients.llm_client._client",
            return_value=_FakeClient(connect_error=httpx.ConnectError("boom")),
        ),
        pytest.raises(LLMServiceUnavailableError, match="unavailable"),
    ):
        async for _ in stream_chat(ChatStreamRequest(message="ping")):
            pass
