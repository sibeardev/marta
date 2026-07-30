"""Optional smoke against a live Ollama + llm-service stack."""

from __future__ import annotations

import json
import socket

import httpx
import pytest

from marta_core.settings import settings

pytestmark = pytest.mark.ollama


def _tcp_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def _llm_service_ready() -> bool:
    url = settings.llm_service_url.rstrip("/")
    try:
        response = httpx.get(f"{url}/health", timeout=2.0)
    except httpx.HTTPError:
        return False
    if response.status_code != 200:
        return False
    body = response.json()
    return bool(body.get("ollama_reachable") and body.get("model_available"))


@pytest.fixture(scope="module")
def live_llm_service() -> str:
    if not _tcp_open("localhost", 11434):
        pytest.skip("Ollama is not reachable on localhost:11434")
    if not _llm_service_ready():
        pytest.skip(
            "llm-service is not ready "
            f"({settings.llm_service_url}/health must be ok with model available)"
        )
    return settings.llm_service_url.rstrip("/")


def test_llm_chat_stream_smoke(live_llm_service: str) -> None:
    events: list[dict[str, object]] = []
    with (
        httpx.Client(timeout=120.0) as client,
        client.stream(
            "POST",
            f"{live_llm_service}/chat/stream",
            json={"message": "Ответь одним словом: ping"},
        ) as response,
    ):
        assert response.status_code == 200
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            payload = line.removeprefix("data:").strip()
            if payload:
                events.append(json.loads(payload))

    types = [str(event.get("type")) for event in events]
    assert "citation" in types
    assert "token" in types or "error" in types
    if "error" not in types:
        assert "done" in types
        assert any(
            event.get("type") == "token" and event.get("content") for event in events
        )
