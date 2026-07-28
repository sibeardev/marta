"""Unit tests for worker pipeline tasks."""

from __future__ import annotations

import hashlib
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import fitz
import pytest

from marta_core.enums import DocumentStatus
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext
from marta_workers.tasks.chunk import chunk_document
from marta_workers.tasks.embed import embed_document
from marta_workers.tasks.extract import _extract_pages, extract_document


def _pdf_bytes(text: str = "Hello Marta") -> bytes:
    doc = fitz.open()
    try:
        page = doc.new_page()
        page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


def _context(*, document_id: uuid.UUID | None = None) -> DocumentContext:
    doc_id = document_id or uuid.uuid4()
    return DocumentContext(
        document_id=doc_id,
        title="policy.pdf",
        checksum_sha256="a" * 64,
        s3_original_key=f"{doc_id}/policy.pdf",
        s3_text_key=None,
    )


def test_extract_pages_reads_pdf_text() -> None:
    pages = _extract_pages(_pdf_bytes("Policy text"))

    assert len(pages) == 1
    assert pages[0][0] == 1
    assert "Policy text" in pages[0][1]


@pytest.mark.asyncio
async def test_extract_document_persists_and_enqueues_chunk() -> None:
    document_id = uuid.uuid4()
    context = _context(document_id=document_id)
    set_status = AsyncMock()
    save_pages = AsyncMock()
    download = AsyncMock(return_value=_pdf_bytes("Hello"))
    upload = AsyncMock()
    chunk_kiq = AsyncMock()

    with (
        patch(
            "marta_workers.tasks.extract.get_document_context",
            new=AsyncMock(return_value=context),
        ),
        patch("marta_workers.tasks.extract.set_document_status", new=set_status),
        patch("marta_workers.tasks.extract.s3.download_bytes", new=download),
        patch("marta_workers.tasks.extract.s3.upload_bytes", new=upload),
        patch("marta_workers.tasks.extract.save_extracted_pages", new=save_pages),
        patch("marta_workers.tasks.chunk.chunk_document") as chunk_task,
    ):
        chunk_task.kiq = chunk_kiq
        result = await extract_document.original_func(document_id=str(document_id))

    assert result == {"document_id": str(document_id)}
    set_status.assert_awaited_once_with(
        document_id=document_id,
        status=DocumentStatus.PROCESSING,
    )
    download.assert_awaited_once_with(key=context.s3_original_key)
    upload.assert_awaited_once()
    assert upload.await_args.kwargs["key"].endswith("/extracted.txt")
    save_pages.assert_awaited_once()
    assert save_pages.await_args.kwargs["document_id"] == document_id
    chunk_kiq.assert_awaited_once_with(document_id=str(document_id))


@pytest.mark.asyncio
async def test_chunk_document_stores_chunks_and_enqueues_embed() -> None:
    document_id = uuid.uuid4()
    pages = [(1, "alpha beta gamma")]
    replace = AsyncMock()
    embed_kiq = AsyncMock()

    with (
        patch(
            "marta_workers.tasks.chunk.load_document_pages",
            new=AsyncMock(return_value=pages),
        ),
        patch(
            "marta_workers.tasks.chunk.chunk_pages",
            return_value=[
                MagicMock(page_number=1, chunk_index=0, text="alpha beta gamma"),
            ],
        ),
        patch("marta_workers.tasks.chunk.replace_document_chunks", new=replace),
        patch("marta_workers.tasks.embed.embed_document") as embed_task,
    ):
        embed_task.kiq = embed_kiq
        result = await chunk_document.original_func(document_id=str(document_id))

    assert result == {"document_id": str(document_id)}
    replace.assert_awaited_once()
    stored = replace.await_args.kwargs["chunks"]
    assert len(stored) == 1
    assert isinstance(stored[0], Chunk)
    assert stored[0].document_id == document_id
    assert stored[0].text == "alpha beta gamma"
    assert stored[0].content_hash == hashlib.sha256(b"alpha beta gamma").hexdigest()
    embed_kiq.assert_awaited_once_with(document_id=str(document_id))


@pytest.mark.asyncio
async def test_embed_document_indexes_points_and_marks_ready() -> None:
    document_id = uuid.uuid4()
    context = _context(document_id=document_id)
    chunk = Chunk(
        id=uuid.uuid4(),
        document_id=document_id,
        page_number=1,
        chunk_index=0,
        text="hello",
        token_estimate=1,
        qdrant_point_id=uuid.uuid4(),
        content_hash="c" * 64,
    )
    points = [MagicMock()]
    ensure = AsyncMock()
    delete = AsyncMock()
    upsert = AsyncMock()
    set_status = AsyncMock()
    build = AsyncMock(return_value=points)

    with (
        patch(
            "marta_workers.tasks.embed.get_document_context",
            new=AsyncMock(return_value=context),
        ),
        patch("marta_workers.tasks.embed.ensure_collection", new=ensure),
        patch("marta_workers.tasks.embed.delete_document_points", new=delete),
        patch(
            "marta_workers.tasks.embed.load_document_chunks",
            new=AsyncMock(return_value=[chunk]),
        ),
        patch("marta_workers.tasks.embed.build_chunk_points", new=build),
        patch("marta_workers.tasks.embed.upsert_chunk_points", new=upsert),
        patch("marta_workers.tasks.embed.set_document_status", new=set_status),
    ):
        result = await embed_document.original_func(document_id=str(document_id))

    assert result == {"document_id": str(document_id)}
    ensure.assert_awaited_once()
    delete.assert_awaited_once_with(document_id=document_id)
    build.assert_awaited_once_with(chunks=[chunk], context=context)
    upsert.assert_awaited_once_with(points)
    set_status.assert_awaited_once_with(
        document_id=document_id,
        status=DocumentStatus.READY,
    )


@pytest.mark.asyncio
async def test_embed_document_rejects_missing_chunks() -> None:
    document_id = uuid.uuid4()

    with (
        patch(
            "marta_workers.tasks.embed.get_document_context",
            new=AsyncMock(return_value=_context(document_id=document_id)),
        ),
        patch("marta_workers.tasks.embed.ensure_collection", new=AsyncMock()),
        patch("marta_workers.tasks.embed.delete_document_points", new=AsyncMock()),
        patch(
            "marta_workers.tasks.embed.load_document_chunks",
            new=AsyncMock(return_value=[]),
        ),
        pytest.raises(ValueError, match="No chunks found"),
    ):
        await embed_document.original_func(document_id=str(document_id))
