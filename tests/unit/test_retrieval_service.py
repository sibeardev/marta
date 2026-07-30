"""Unit tests for retrieval service."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from qdrant_client.models import ScoredPoint

from marta_api.services.retrieval import retrieve_context
from marta_core.enums import EmbedMode
from marta_core.settings import settings


def _point(
    *,
    text: str,
    document_id: uuid.UUID,
    score: float,
    chunk_index: int = 0,
    page_number: int | None = 1,
    document_title: str | None = "policy.pdf",
    missing: set[str] | None = None,
) -> ScoredPoint:
    payload: dict[str, object] = {
        "text": text,
        "document_id": str(document_id),
        "chunk_index": chunk_index,
        "page_number": page_number,
        "document_title": document_title,
    }
    if missing:
        for key in missing:
            payload.pop(key, None)
    return ScoredPoint(
        id=str(uuid.uuid4()),
        version=1,
        score=score,
        payload=payload,
        vector=None,
    )


@pytest.mark.asyncio
async def test_retrieve_context_embeds_query_and_maps_chunks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "retrieval_top_k", 3)
    monkeypatch.setattr(settings, "retrieval_score_threshold", 0.5)
    document_id = uuid.uuid4()
    points = [
        _point(text="first", document_id=document_id, score=0.9, chunk_index=0),
        _point(text="second", document_id=document_id, score=0.8, chunk_index=1),
    ]
    embed = AsyncMock(return_value=[[0.1, 0.2, 0.3]])
    search = AsyncMock(return_value=points)

    with (
        patch("marta_api.services.retrieval.embed_texts", new=embed),
        patch("marta_api.services.retrieval.search_similar_chunks", new=search),
    ):
        chunks = await retrieve_context("what is the policy?")

    assert len(chunks) == 2
    assert chunks[0].text == "first"
    assert chunks[0].document_id == document_id
    assert chunks[0].document_title == "policy.pdf"
    assert chunks[0].page_number == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].score == 0.9
    embed.assert_awaited_once_with(["what is the policy?"], mode=EmbedMode.QUERY)
    search.assert_awaited_once_with(
        query_vector=[0.1, 0.2, 0.3],
        limit=3,
        score_threshold=0.5,
    )


@pytest.mark.asyncio
async def test_retrieve_context_uses_explicit_overrides() -> None:
    embed = AsyncMock(return_value=[[0.4, 0.5, 0.6]])
    search = AsyncMock(return_value=[])

    with (
        patch("marta_api.services.retrieval.embed_texts", new=embed),
        patch("marta_api.services.retrieval.search_similar_chunks", new=search),
    ):
        chunks = await retrieve_context(
            "query",
            top_k=7,
            score_threshold=0.2,
        )

    assert chunks == []
    search.assert_awaited_once_with(
        query_vector=[0.4, 0.5, 0.6],
        limit=7,
        score_threshold=0.2,
    )


@pytest.mark.asyncio
async def test_retrieve_context_skips_invalid_payload() -> None:
    document_id = uuid.uuid4()
    points = [
        _point(text="ok", document_id=document_id, score=0.9),
        _point(
            text="broken",
            document_id=document_id,
            score=0.8,
            missing={"document_id"},
        ),
        ScoredPoint(
            id=str(uuid.uuid4()),
            version=1,
            score=0.7,
            payload={
                "text": "bad types",
                "document_id": "not-a-uuid",
                "chunk_index": "nope",
            },
            vector=None,
        ),
    ]
    embed = AsyncMock(return_value=[[0.1, 0.2, 0.3]])
    search = AsyncMock(return_value=points)

    with (
        patch("marta_api.services.retrieval.embed_texts", new=embed),
        patch("marta_api.services.retrieval.search_similar_chunks", new=search),
    ):
        chunks = await retrieve_context("query")

    assert len(chunks) == 1
    assert chunks[0].text == "ok"


@pytest.mark.asyncio
async def test_retrieve_context_raises_when_embedding_empty() -> None:
    embed = AsyncMock(return_value=[])

    with (
        patch("marta_api.services.retrieval.embed_texts", new=embed),
        pytest.raises(ValueError, match="no vectors"),
    ):
        await retrieve_context("query")


@pytest.mark.asyncio
async def test_retrieve_context_returns_empty_when_qdrant_empty() -> None:
    embed = AsyncMock(return_value=[[0.1, 0.2]])
    search = AsyncMock(return_value=[])

    with (
        patch("marta_api.services.retrieval.embed_texts", new=embed),
        patch("marta_api.services.retrieval.search_similar_chunks", new=search),
    ):
        chunks = await retrieve_context("unknown topic")

    assert chunks == []
