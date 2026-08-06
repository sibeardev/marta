"""Unit tests for LangChain → Qdrant index bridge."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest

from marta_core.qdrant import PointStruct
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext
from marta_workers.langchain_.index import (
    RETRIEVAL_PAYLOAD_KEYS,
    index_chunks_in_qdrant,
)


def _chunk(*, text: str = "hello", index: int = 0) -> Chunk:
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


def _context(*, document_id: uuid.UUID | None = None) -> DocumentContext:
    doc_id = document_id or uuid.uuid4()
    return DocumentContext(
        document_id=doc_id,
        title="policy.pdf",
        checksum_sha256="b" * 64,
        s3_original_key=f"{doc_id}/policy.pdf",
        s3_text_key=None,
    )


@pytest.mark.asyncio
async def test_index_chunks_in_qdrant_uses_legacy_pipeline() -> None:
    context = _context()
    chunks = [_chunk(text="one", index=0), _chunk(text="two", index=1)]
    points = [
        PointStruct(
            id=str(chunks[0].qdrant_point_id),
            vector=[0.1, 0.2],
            payload={
                "document_id": str(context.document_id),
                "chunk_id": str(chunks[0].id),
                "page_number": 1,
                "chunk_index": 0,
                "text": "one",
                "document_title": "policy.pdf",
                "content_hash": "a" * 64,
            },
        )
    ]

    ensure = AsyncMock()
    delete = AsyncMock()
    build = AsyncMock(return_value=points)
    upsert = AsyncMock()

    with (
        patch("marta_workers.langchain_.index.ensure_collection", new=ensure),
        patch("marta_workers.langchain_.index.delete_document_points", new=delete),
        patch("marta_workers.langchain_.index.build_chunk_points", new=build),
        patch("marta_workers.langchain_.index.upsert_chunk_points", new=upsert),
    ):
        count = await index_chunks_in_qdrant(chunks=chunks, context=context)

    assert count == 1
    ensure.assert_awaited_once()
    delete.assert_awaited_once_with(document_id=context.document_id)
    build.assert_awaited_once_with(chunks=chunks, context=context)
    upsert.assert_awaited_once_with(points)
    payload = points[0].payload
    assert payload is not None
    assert payload.keys() >= RETRIEVAL_PAYLOAD_KEYS


@pytest.mark.asyncio
async def test_index_chunks_in_qdrant_rejects_empty() -> None:
    with pytest.raises(ValueError, match="No chunks"):
        await index_chunks_in_qdrant(chunks=[], context=_context())
