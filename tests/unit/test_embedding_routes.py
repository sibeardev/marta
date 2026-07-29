"""Unit tests for embedding service HTTP routes."""

from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from marta_core.enums import EmbedMode
from marta_embedding.main import app


@pytest.fixture
def embedding_client() -> Iterator[tuple[TestClient, MagicMock]]:
    service = MagicMock()
    service.model_name = "intfloat/multilingual-e5-small"
    service.dim = 384
    service.is_loaded = True
    service.encode.return_value = [[0.1, 0.2, 0.3]]

    with (
        patch("marta_embedding.routers.health.embedding_service", service),
        patch("marta_embedding.routers.embed.embedding_service", service),
        TestClient(app) as client,
    ):
        yield client, service


def test_health_returns_ok_when_model_loaded(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    service.is_loaded = True

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model": "intfloat/multilingual-e5-small",
        "dim": 384,
        "loaded": True,
    }


def test_health_returns_starting_when_model_not_loaded(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    service.is_loaded = False

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "starting"
    assert response.json()["loaded"] is False


def test_embed_returns_503_when_model_not_loaded(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    service.is_loaded = False

    response = client.post("/embed", json={"texts": ["hello"]})

    assert response.status_code == 503
    assert response.json()["detail"] == "Embedding model is not loaded"


def test_embed_returns_embeddings_passage_by_default(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    vectors = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    service.encode.return_value = vectors

    response = client.post("/embed", json={"texts": ["hello", "world"]})

    assert response.status_code == 200
    assert response.json() == {
        "embeddings": vectors,
        "model_name": "intfloat/multilingual-e5-small",
    }
    service.encode.assert_called_once_with(
        ["hello", "world"],
        mode=EmbedMode.PASSAGE,
    )


def test_embed_returns_500_on_dimension_mismatch(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    service.encode.side_effect = ValueError("got 2, expected 384")

    response = client.post("/embed", json={"texts": ["hello"]})

    assert response.status_code == 500
    assert "expected 384" in response.json()["detail"]


def test_embed_query_mode(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, service = embedding_client
    vectors = [[0.1, 0.2, 0.3]]
    service.encode.return_value = vectors

    response = client.post("/embed", json={"texts": ["search term"], "mode": "query"})

    assert response.status_code == 200
    assert response.json()["embeddings"] == vectors
    service.encode.assert_called_once_with(
        ["search term"],
        mode=EmbedMode.QUERY,
    )


def test_embed_rejects_empty_texts(
    embedding_client: tuple[TestClient, MagicMock],
) -> None:
    client, _ = embedding_client

    response = client.post("/embed", json={"texts": []})

    assert response.status_code == 422
