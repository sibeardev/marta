"""Unit tests for API search routes."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from marta_api.auth.deps import get_current_user
from marta_api.main import app
from marta_contracts.chat import ContextChunk


def test_search_returns_chunks_with_scores(
    client: TestClient,
    override_user,
) -> None:
    document_id = uuid.uuid4()
    chunks = [
        ContextChunk(
            text="Отпуск 28 дней",
            document_id=document_id,
            document_title="policy.pdf",
            page_number=1,
            chunk_index=0,
            score=0.91,
        )
    ]
    retrieve = AsyncMock(return_value=chunks)

    with patch("marta_api.routers.search.retrieve_context", new=retrieve):
        response = client.post(
            "/api/v1/search",
            headers={"Authorization": "Bearer fake"},
            json={"query": "отпуск", "top_k": 3},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "отпуск"
    assert body["chunks"] == [
        {
            "text": "Отпуск 28 дней",
            "document_id": str(document_id),
            "document_title": "policy.pdf",
            "page_number": 1,
            "chunk_index": 0,
            "score": 0.91,
        }
    ]
    retrieve.assert_awaited_once_with("отпуск", top_k=3)


def test_search_allows_empty_results(
    client: TestClient,
    override_user,
) -> None:
    with patch(
        "marta_api.routers.search.retrieve_context",
        new=AsyncMock(return_value=[]),
    ):
        response = client.post(
            "/api/v1/search",
            headers={"Authorization": "Bearer fake"},
            json={"query": "nothing"},
        )

    assert response.status_code == 200
    assert response.json() == {"query": "nothing", "chunks": []}


def test_search_passes_default_top_k_as_none(
    client: TestClient,
    override_user,
) -> None:
    retrieve = AsyncMock(return_value=[])

    with patch("marta_api.routers.search.retrieve_context", new=retrieve):
        response = client.post(
            "/api/v1/search",
            headers={"Authorization": "Bearer fake"},
            json={"query": "policy"},
        )

    assert response.status_code == 200
    retrieve.assert_awaited_once_with("policy", top_k=None)


def test_search_returns_503_when_retrieval_fails(
    client: TestClient,
    override_user,
) -> None:
    with patch(
        "marta_api.routers.search.retrieve_context",
        new=AsyncMock(side_effect=RuntimeError("qdrant down")),
    ):
        response = client.post(
            "/api/v1/search",
            headers={"Authorization": "Bearer fake"},
            json={"query": "ping"},
        )

    assert response.status_code == 503
    assert "Retrieval unavailable" in response.json()["detail"]


def test_search_allowed_for_viewer(
    client: TestClient,
    viewer_user,
) -> None:
    async def _viewer_override():
        return viewer_user

    app.dependency_overrides[get_current_user] = _viewer_override

    with patch(
        "marta_api.routers.search.retrieve_context",
        new=AsyncMock(return_value=[]),
    ):
        response = client.post(
            "/api/v1/search",
            headers={"Authorization": "Bearer fake"},
            json={"query": "policy"},
        )

    assert response.status_code == 200


def test_search_requires_auth(client: TestClient) -> None:
    response = client.post("/api/v1/search", json={"query": "ping"})

    assert response.status_code == 401


def test_search_rejects_empty_query(
    client: TestClient,
    override_user,
) -> None:
    response = client.post(
        "/api/v1/search",
        headers={"Authorization": "Bearer fake"},
        json={"query": ""},
    )

    assert response.status_code == 422


def test_search_rejects_invalid_top_k(
    client: TestClient,
    override_user,
) -> None:
    response = client.post(
        "/api/v1/search",
        headers={"Authorization": "Bearer fake"},
        json={"query": "policy", "top_k": 0},
    )

    assert response.status_code == 422
