"""Unit tests for LangChain ingest_document task."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import fitz
import pytest
from langchain_core.documents import Document

from marta_core.enums import DocumentStatus
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext
from marta_workers.tasks.ingest import ingest_document


def _pdf_bytes(text: str = "Hello Marta") -> bytes:
    doc = fitz.open()
    try:
        page = doc.new_page()
        page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


def _context(*, document_id: uuid.UUID) -> DocumentContext:
    return DocumentContext(
        document_id=document_id,
        title="policy.pdf",
        checksum_sha256="a" * 64,
        s3_original_key=f"{document_id}/policy.pdf",
        s3_text_key=None,
    )


def _chunk(*, document_id: uuid.UUID) -> Chunk:
    return Chunk(
        id=uuid.uuid4(),
        document_id=document_id,
        page_number=1,
        chunk_index=0,
        text="Hello Marta",
        token_estimate=2,
        qdrant_point_id=uuid.uuid4(),
        content_hash="b" * 64,
    )


@pytest.mark.asyncio
async def test_ingest_document_runs_full_pipeline() -> None:
    document_id = uuid.uuid4()
    context = _context(document_id=document_id)
    page_docs = [
        Document(
            page_content="Hello Marta",
            metadata={"page_number": 1, "page": 1, "total_pages": 1},
        )
    ]
    chunk_docs = list(page_docs)
    chunks = [_chunk(document_id=document_id)]

    set_status = AsyncMock()
    download = AsyncMock(return_value=_pdf_bytes("Hello Marta"))
    upload = AsyncMock()
    persist_pages = AsyncMock()
    persist_chunk_rows = AsyncMock(return_value=chunks)
    load_chunks = AsyncMock(return_value=chunks)
    index = AsyncMock(return_value=1)

    with (
        patch(
            "marta_workers.tasks.ingest.get_document_context",
            new=AsyncMock(return_value=context),
        ),
        patch("marta_workers.tasks.ingest.set_document_status", new=set_status),
        patch("marta_workers.tasks.ingest.s3.download_bytes", new=download),
        patch("marta_workers.tasks.ingest.s3.upload_bytes", new=upload),
        patch(
            "marta_workers.tasks.ingest.load_pdf_documents",
            return_value=page_docs,
        ) as load_pdf,
        patch(
            "marta_workers.tasks.ingest.persist_extracted_pages",
            new=persist_pages,
        ),
        patch(
            "marta_workers.tasks.ingest.split_documents",
            return_value=chunk_docs,
        ) as split,
        patch(
            "marta_workers.tasks.ingest.persist_chunks",
            new=persist_chunk_rows,
        ),
        patch(
            "marta_workers.tasks.ingest.load_document_chunks",
            new=load_chunks,
        ),
        patch(
            "marta_workers.tasks.ingest.index_chunks_in_qdrant",
            new=index,
        ),
    ):
        result = await ingest_document.original_func(document_id=str(document_id))

    assert result == {"document_id": str(document_id)}
    load_pdf.assert_called_once()
    split.assert_called_once_with(page_docs)
    download.assert_awaited_once_with(key=context.s3_original_key)
    upload.assert_awaited_once()
    upload_call = upload.await_args
    assert upload_call is not None
    assert upload_call.kwargs["key"].endswith("/extracted.txt")
    persist_pages.assert_awaited_once()
    persist_chunk_rows.assert_awaited_once()
    load_chunks.assert_awaited_once_with(document_id=document_id)
    index.assert_awaited_once_with(chunks=chunks, context=context)
    assert set_status.await_count == 2
    assert set_status.await_args_list[0].kwargs == {
        "document_id": document_id,
        "status": DocumentStatus.PROCESSING,
    }
    assert set_status.await_args_list[1].kwargs == {
        "document_id": document_id,
        "status": DocumentStatus.READY,
    }
