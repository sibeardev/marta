"""Unit tests for LLM service health route."""

from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from marta_llm.main import app


@pytest.fixture
def llm_client() -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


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
