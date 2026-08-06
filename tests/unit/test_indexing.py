"""Unit tests for Qdrant point building."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest

from marta_core.settings import settings
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext
from marta_workers.ingestion.index import build_chunk_points


def _chunk(*, text: str, index: int) -> Chunk:
    return Chunk(
        id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        page_number=1,
        chunk_index=index,
        text=text,
        token_estimate=1,
        qdrant_point_id=uuid.uuid4(),
        content_hash="a" * 64,
    )


def _context() -> DocumentContext:
    return DocumentContext(
        document_id=uuid.uuid4(),
        title="policy.pdf",
        checksum_sha256="b" * 64,
        s3_original_key="doc/policy.pdf",
        s3_text_key=None,
    )


@pytest.mark.asyncio
async def test_build_chunk_points_batches_and_builds_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "embedding_batch_size", 2)
    monkeypatch.setattr(settings, "embedding_dim", 3)
    chunks = [_chunk(text=f"t{i}", index=i) for i in range(3)]
    context = _context()
    vectors = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
        [0.7, 0.8, 0.9],
    ]
    embed = AsyncMock(side_effect=[vectors[:2], vectors[2:]])

    with patch("marta_workers.ingestion.index.embed_texts", new=embed):
        points = await build_chunk_points(chunks=chunks, context=context)

    assert len(points) == 3
    assert embed.await_count == 2
    assert points[0].id == str(chunks[0].qdrant_point_id)
    assert points[0].vector == vectors[0]
    assert points[0].payload == {
        "document_id": str(context.document_id),
        "chunk_id": str(chunks[0].id),
        "page_number": 1,
        "chunk_index": 0,
        "text": "t0",
        "document_title": "policy.pdf",
        "content_hash": "a" * 64,
    }


@pytest.mark.asyncio
async def test_build_chunk_points_rejects_vector_count_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "embedding_batch_size", 2)
    monkeypatch.setattr(settings, "embedding_dim", 2)
    chunks = [_chunk(text="one", index=0), _chunk(text="two", index=1)]

    with (
        patch(
            "marta_workers.ingestion.index.embed_texts",
            new=AsyncMock(return_value=[[0.1, 0.2]]),
        ),
        pytest.raises(ValueError, match="unexpected vector count"),
    ):
        await build_chunk_points(chunks=chunks, context=_context())


@pytest.mark.asyncio
async def test_build_chunk_points_rejects_wrong_dimension(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "embedding_batch_size", 8)
    monkeypatch.setattr(settings, "embedding_dim", 3)
    chunks = [_chunk(text="one", index=0)]

    with (
        patch(
            "marta_workers.ingestion.index.embed_texts",
            new=AsyncMock(return_value=[[0.1, 0.2]]),
        ),
        pytest.raises(ValueError, match="unexpected dimension"),
    ):
        await build_chunk_points(chunks=chunks, context=_context())
