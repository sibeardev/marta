"""Unit tests for Qdrant helpers."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from qdrant_client.models import ScoredPoint

from marta_core.qdrant import search_similar_chunks
from marta_core.settings import settings


@pytest.mark.asyncio
async def test_search_similar_chunks_queries_collection() -> None:
    query_vector = [0.1, 0.2, 0.3]
    points = [
        ScoredPoint(
            id="point-1",
            version=1,
            score=0.9,
            payload={"text": "chunk 1"},
            vector=None,
        )
    ]
    client = AsyncMock()
    client.query_points.return_value = SimpleNamespace(points=points)

    with patch("marta_core.qdrant._client", return_value=client):
        result = await search_similar_chunks(
            query_vector=query_vector,
            limit=5,
            score_threshold=0.7,
        )

    assert result == points
    client.query_points.assert_awaited_once_with(
        collection_name=settings.qdrant_collection,
        query=query_vector,
        limit=5,
        with_payload=True,
        with_vectors=False,
        score_threshold=0.7,
    )
    client.close.assert_awaited_once()
