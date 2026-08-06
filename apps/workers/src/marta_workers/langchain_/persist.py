"""Persist LangChain Documents into PostgreSQL pages and chunks."""

from __future__ import annotations

import hashlib
import uuid

from langchain_core.documents import Document

from marta_db.models import Chunk
from marta_workers.db.chunk import replace_document_chunks
from marta_workers.db.documents import save_extracted_pages
from marta_workers.langchain_.loaders import documents_to_pages


def _page_number(document: Document) -> int:
    page_number = document.metadata.get("page_number")
    if not isinstance(page_number, int):
        msg = "Document metadata is missing integer page_number"
        raise ValueError(msg)
    return page_number


def chunks_from_documents(
    *,
    document_id: uuid.UUID,
    documents: list[Document],
) -> list[Chunk]:
    """Map split LangChain Documents to Chunk ORM rows."""
    chunks: list[Chunk] = []
    chunk_index = 0
    for document in documents:
        text = document.page_content.strip()
        if not text:
            continue
        chunks.append(
            Chunk(
                document_id=document_id,
                page_number=_page_number(document),
                chunk_index=chunk_index,
                text=text,
                content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            )
        )
        chunk_index += 1
    return chunks


async def persist_extracted_pages(
    *,
    document_id: uuid.UUID,
    text_key: str,
    page_documents: list[Document],
) -> None:
    """Save page-level Documents via existing ``save_extracted_pages`` helper."""
    pages = documents_to_pages(page_documents)
    await save_extracted_pages(
        document_id=document_id,
        text_key=text_key,
        pages=pages,
    )


async def persist_chunks(
    *,
    document_id: uuid.UUID,
    chunk_documents: list[Document],
) -> list[Chunk]:
    """Replace document chunks in PostgreSQL from split Documents."""
    chunks = chunks_from_documents(
        document_id=document_id,
        documents=chunk_documents,
    )
    await replace_document_chunks(document_id=document_id, chunks=chunks)
    return chunks
