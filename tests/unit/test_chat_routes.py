"""Unit tests for API chat routes."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from marta_api.auth.deps import get_current_user
from marta_api.clients.llm_client import LLMServiceUnavailableError
from marta_api.main import app
from marta_contracts.chat import ChatStreamEvent, ChatStreamRequest, ContextChunk


def _parse_sse_data(body: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for block in body.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                payload = line.removeprefix("data:").strip()
                if payload:
                    events.append(json.loads(payload))
    return events


def test_chat_stream_retrieves_context_and_proxies_sse(
    client: TestClient,
    override_user,
) -> None:
    document_id = uuid.uuid4()
    context = [
        ContextChunk(
            text="Отпуск 28 дней",
            document_id=document_id,
            document_title="policy.pdf",
            page_number=1,
            chunk_index=0,
            score=0.91,
        )
    ]
    captured: dict[str, object] = {}

    async def fake_stream(
        request: ChatStreamRequest,
    ) -> AsyncIterator[ChatStreamEvent]:
        captured["request"] = request
        yield ChatStreamEvent(type="citation", citations=request.context)
        yield ChatStreamEvent(type="token", content="28")
        yield ChatStreamEvent(type="done")

    with (
        patch(
            "marta_api.routers.chat.retrieve_context",
            new=AsyncMock(return_value=context),
        ),
        patch(
            "marta_api.routers.chat.stream_chat",
            new=fake_stream,
        ),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "Сколько дней отпуска?"},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse_data(response.text)
    assert events[0]["type"] == "citation"
    assert events[0]["citations"][0]["document_id"] == str(document_id)
    assert events[1] == {"type": "token", "content": "28", "citations": None}
    assert events[2] == {"type": "done", "content": None, "citations": None}

    llm_request = captured["request"]
    assert isinstance(llm_request, ChatStreamRequest)
    assert llm_request.message == "Сколько дней отпуска?"
    assert llm_request.context == context


def test_chat_stream_returns_503_when_retrieval_fails(
    client: TestClient,
    override_user,
) -> None:
    with patch(
        "marta_api.routers.chat.retrieve_context",
        new=AsyncMock(side_effect=RuntimeError("qdrant down")),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "ping"},
        )

    assert response.status_code == 503
    assert "Retrieval unavailable" in response.json()["detail"]


def test_chat_stream_emits_error_when_llm_unavailable(
    client: TestClient,
    override_user,
) -> None:
    async def fake_stream(
        _request: ChatStreamRequest,
    ) -> AsyncIterator[ChatStreamEvent]:
        raise LLMServiceUnavailableError("llm-service is unavailable")
        yield  # pragma: no cover

    with (
        patch(
            "marta_api.routers.chat.retrieve_context",
            new=AsyncMock(return_value=[]),
        ),
        patch(
            "marta_api.routers.chat.stream_chat",
            new=fake_stream,
        ),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "ping"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert events == [
        {
            "type": "error",
            "content": "llm-service is unavailable",
            "citations": None,
        }
    ]


def test_chat_stream_forbidden_for_viewer(
    client: TestClient,
    viewer_user,
) -> None:
    async def _viewer_override():
        return viewer_user

    app.dependency_overrides[get_current_user] = _viewer_override

    response = client.post(
        "/api/v1/chat/stream",
        headers={"Authorization": "Bearer fake"},
        json={"message": "ping"},
    )

    assert response.status_code == 403


def test_chat_stream_requires_auth(client: TestClient) -> None:
    response = client.post(
        "/api/v1/chat/stream",
        json={"message": "ping"},
    )

    assert response.status_code == 401


def test_chat_stream_allows_empty_qdrant_context(
    client: TestClient,
    override_user,
) -> None:
    captured: dict[str, object] = {}

    async def fake_stream(
        request: ChatStreamRequest,
    ) -> AsyncIterator[ChatStreamEvent]:
        captured["request"] = request
        yield ChatStreamEvent(type="citation", citations=[])
        yield ChatStreamEvent(type="token", content="нет документов")
        yield ChatStreamEvent(type="done")

    with (
        patch(
            "marta_api.routers.chat.retrieve_context",
            new=AsyncMock(return_value=[]),
        ),
        patch(
            "marta_api.routers.chat.stream_chat",
            new=fake_stream,
        ),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "Что в политике?"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert events[0]["citations"] == []
    assert events[1]["content"] == "нет документов"
    llm_request = captured["request"]
    assert isinstance(llm_request, ChatStreamRequest)
    assert llm_request.context == []


def test_chat_stream_returns_503_when_embedding_unavailable(
    client: TestClient,
    override_user,
) -> None:
    with patch(
        "marta_api.routers.chat.retrieve_context",
        new=AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "embedding down",
                request=httpx.Request("POST", "http://embedding/embed"),
                response=httpx.Response(503),
            )
        ),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "ping"},
        )

    assert response.status_code == 503
    assert "Retrieval unavailable" in response.json()["detail"]


def test_chat_stream_logs_structured_fields(
    client: TestClient,
    override_user,
    caplog,
) -> None:
    async def fake_stream(
        _request: ChatStreamRequest,
    ) -> AsyncIterator[ChatStreamEvent]:
        yield ChatStreamEvent(type="done")

    with (
        patch(
            "marta_api.routers.chat.retrieve_context",
            new=AsyncMock(return_value=[]),
        ),
        patch(
            "marta_api.routers.chat.stream_chat",
            new=fake_stream,
        ),
        patch(
            "marta_api.routers.chat.settings.ollama_model",
            "qwen2.5:7b",
        ),
        caplog.at_level(logging.INFO, logger="marta_api.routers.chat"),
    ):
        response = client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": "Bearer fake"},
            json={"message": "hello"},
        )

    assert response.status_code == 200
    completed = [
        record
        for record in caplog.records
        if record.getMessage() == "Chat stream completed"
    ]
    assert len(completed) == 1
    extra = completed[0].extra_data  # type: ignore[attr-defined]
    assert extra["query_length"] == 5
    assert extra["context_chunks"] == 0
    assert extra["model"] == "qwen2.5:7b"
    assert isinstance(extra["duration_ms"], int)
    assert extra["duration_ms"] >= 0
