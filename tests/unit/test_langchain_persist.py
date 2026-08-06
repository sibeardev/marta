"""Unit tests for LangChain → PostgreSQL persist mapping."""

from __future__ import annotations

import hashlib
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.documents import Document

from marta_workers.chunking import estimate_tokens
from marta_workers.langchain_.persist import (
    chunks_from_documents,
    persist_chunks,
    persist_extracted_pages,
)


def _chunk_doc(text: str, *, page: int) -> Document:
    return Document(
        page_content=text,
        metadata={"page_number": page, "page": page},
    )


def test_chunks_from_documents_maps_fields() -> None:
    document_id = uuid.uuid4()
    text = "Leave policy text"
    chunks = chunks_from_documents(
        document_id=document_id,
        documents=[
            _chunk_doc(text, page=2),
            _chunk_doc("  ", page=2),
            _chunk_doc("Second chunk", page=3),
        ],
    )

    assert len(chunks) == 2
    assert chunks[0].document_id == document_id
    assert chunks[0].page_number == 2
    assert chunks[0].chunk_index == 0
    assert chunks[0].text == text
    assert chunks[0].token_estimate == estimate_tokens(text)
    assert chunks[0].content_hash == hashlib.sha256(text.encode()).hexdigest()
    assert chunks[1].chunk_index == 1
    assert chunks[1].page_number == 3


def test_chunks_from_documents_requires_page_number() -> None:
    with pytest.raises(ValueError, match="page_number"):
        chunks_from_documents(
            document_id=uuid.uuid4(),
            documents=[Document(page_content="x", metadata={})],
        )


@pytest.mark.asyncio
async def test_persist_extracted_pages_delegates_to_db_helper() -> None:
    document_id = uuid.uuid4()
    pages = [
        Document(page_content="a", metadata={"page_number": 1}),
        Document(page_content="b", metadata={"page_number": 2}),
    ]
    save = AsyncMock()

    with patch(
        "marta_workers.langchain_.persist.save_extracted_pages",
        new=save,
    ):
        await persist_extracted_pages(
            document_id=document_id,
            text_key=f"{document_id}/extracted.txt",
            page_documents=pages,
        )

    save.assert_awaited_once_with(
        document_id=document_id,
        text_key=f"{document_id}/extracted.txt",
        pages=[(1, "a"), (2, "b")],
    )


@pytest.mark.asyncio
async def test_persist_chunks_replaces_rows() -> None:
    document_id = uuid.uuid4()
    replace = AsyncMock()

    with patch(
        "marta_workers.langchain_.persist.replace_document_chunks",
        new=replace,
    ):
        chunks = await persist_chunks(
            document_id=document_id,
            chunk_documents=[_chunk_doc("hello", page=1)],
        )

    assert len(chunks) == 1
    replace.assert_awaited_once()
    call = replace.await_args
    assert call is not None
    assert call.kwargs["document_id"] == document_id
    assert call.kwargs["chunks"] == chunks
