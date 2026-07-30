"""Unit tests for LLM service routes."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator, Iterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from prometheus_client import Counter

from marta_llm.main import app
from marta_llm.metrics import LLM_TOKENS
from marta_llm.ollama_client import OllamaModelNotFoundError, OllamaUnavailableError


def _counter_value(counter: Counter) -> float:
    for metric in counter.collect():
        for sample in metric.samples:
            if sample.name == "llm_tokens_total":
                return float(sample.value)
    return 0.0


@pytest.fixture
def llm_client() -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


def _parse_sse_data(body: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for block in body.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                payload = line.removeprefix("data:").strip()
                if payload:
                    events.append(json.loads(payload))
    return events


def test_health_ok_when_ollama_and_model_ready(llm_client: TestClient) -> None:
    with patch(
        "marta_llm.routers.health.check_health",
        new=AsyncMock(
            return_value={
                "ollama_reachable": True,
                "model_available": True,
                "model": "qwen2.5:7b",
            }
        ),
    ):
        response = llm_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model": "qwen2.5:7b",
        "ollama_reachable": True,
        "model_available": True,
    }


def test_health_degraded_when_model_missing(llm_client: TestClient) -> None:
    with patch(
        "marta_llm.routers.health.check_health",
        new=AsyncMock(
            return_value={
                "ollama_reachable": True,
                "model_available": False,
                "model": "qwen2.5:7b",
            }
        ),
    ):
        response = llm_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["model_available"] is False


def test_health_unavailable_when_ollama_down(llm_client: TestClient) -> None:
    with patch(
        "marta_llm.routers.health.check_health",
        new=AsyncMock(
            return_value={
                "ollama_reachable": False,
                "model_available": False,
                "model": "qwen2.5:7b",
            }
        ),
    ):
        response = llm_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert response.json()["ollama_reachable"] is False


def test_chat_stream_emits_citation_tokens_and_done(llm_client: TestClient) -> None:
    document_id = uuid.uuid4()

    async def fake_stream(_messages: object) -> AsyncIterator[str]:
        yield "Hel"
        yield "lo"

    with patch(
        "marta_llm.routers.chat.stream_from_ollama",
        new=fake_stream,
    ):
        response = llm_client.post(
            "/chat/stream",
            json={
                "message": "Что в политике?",
                "context": [
                    {
                        "text": "Отпуск 28 дней",
                        "document_id": str(document_id),
                        "document_title": "policy.pdf",
                        "page_number": 1,
                        "chunk_index": 0,
                        "score": 0.91,
                    }
                ],
            },
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse_data(response.text)
    assert events[0]["type"] == "citation"
    assert events[0]["citations"] == [
        {
            "text": "Отпуск 28 дней",
            "document_id": str(document_id),
            "document_title": "policy.pdf",
            "page_number": 1,
            "chunk_index": 0,
            "score": 0.91,
        }
    ]
    assert events[1] == {"type": "token", "content": "Hel", "citations": None}
    assert events[2] == {"type": "token", "content": "lo", "citations": None}
    assert events[3] == {"type": "done", "content": None, "citations": None}


def test_chat_stream_allows_empty_context(llm_client: TestClient) -> None:
    captured: dict[str, object] = {}

    async def fake_stream(messages: object) -> AsyncIterator[str]:
        captured["messages"] = messages
        yield "нет документов"

    with patch(
        "marta_llm.routers.chat.stream_from_ollama",
        new=fake_stream,
    ):
        response = llm_client.post(
            "/chat/stream",
            json={"message": "Что в политике?"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert events[0] == {"type": "citation", "content": None, "citations": []}
    assert events[1] == {
        "type": "token",
        "content": "нет документов",
        "citations": None,
    }
    assert events[2] == {"type": "done", "content": None, "citations": None}

    messages = captured["messages"]
    assert isinstance(messages, list)
    system = messages[0]
    assert isinstance(system, dict)
    assert "Контекст отсутствует." in system["content"]
    assert "Контекст пуст" in system["content"]


def test_chat_stream_emits_error_when_ollama_unavailable(
    llm_client: TestClient,
) -> None:
    async def fake_stream(_messages: object) -> AsyncIterator[str]:
        raise OllamaUnavailableError("Ollama is unavailable")
        yield  # pragma: no cover

    with patch(
        "marta_llm.routers.chat.stream_from_ollama",
        new=fake_stream,
    ):
        response = llm_client.post(
            "/chat/stream",
            json={"message": "ping"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert events[0]["type"] == "citation"
    assert events[0]["citations"] == []
    assert events[1] == {
        "type": "error",
        "content": "Ollama is unavailable",
        "citations": None,
    }


def test_chat_stream_stops_when_client_disconnects(llm_client: TestClient) -> None:
    consumed: list[str] = []

    async def fake_stream(_messages: object) -> AsyncIterator[str]:
        for token in ("a", "b", "c"):
            consumed.append(token)
            yield token

    disconnect_after_token = iter([False, True])

    async def fake_is_disconnected(_self: object) -> bool:
        return next(disconnect_after_token)

    with (
        patch(
            "marta_llm.routers.chat.stream_from_ollama",
            new=fake_stream,
        ),
        patch(
            "starlette.requests.Request.is_disconnected",
            new=fake_is_disconnected,
        ),
    ):
        response = llm_client.post(
            "/chat/stream",
            json={"message": "ping"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert [event["type"] for event in events] == ["citation", "token", "token"]
    assert events[1]["content"] == "a"
    assert events[2]["content"] == "b"
    assert consumed == ["a", "b"]


def test_chat_stream_increments_llm_tokens_metric(llm_client: TestClient) -> None:
    async def fake_stream(_messages: object) -> AsyncIterator[str]:
        yield "Hel"
        yield "lo"

    before = _counter_value(LLM_TOKENS)
    with patch(
        "marta_llm.routers.chat.stream_from_ollama",
        new=fake_stream,
    ):
        response = llm_client.post(
            "/chat/stream",
            json={"message": "ping"},
        )

    assert response.status_code == 200
    assert _counter_value(LLM_TOKENS) == before + 2

    metrics = llm_client.get("/metrics")
    assert metrics.status_code == 200
    assert "llm_tokens_total" in metrics.text


def test_chat_stream_emits_error_when_model_missing(llm_client: TestClient) -> None:
    async def fake_stream(_messages: object) -> AsyncIterator[str]:
        raise OllamaModelNotFoundError(
            "Model 'qwen2.5:7b' not found in Ollama. "
            "Run: make ollama-pull OLLAMA_MODEL=qwen2.5:7b."
        )
        yield  # pragma: no cover

    with patch(
        "marta_llm.routers.chat.stream_from_ollama",
        new=fake_stream,
    ):
        response = llm_client.post(
            "/chat/stream",
            json={"message": "ping"},
        )

    assert response.status_code == 200
    events = _parse_sse_data(response.text)
    assert events[0]["type"] == "citation"
    assert events[1]["type"] == "error"
    assert "ollama-pull" in str(events[1]["content"])
