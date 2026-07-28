"""Persistence helpers for worker document operations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select

from marta_db.models import Document, DocumentPage
from marta_db.session import worker_session


@dataclass(frozen=True, slots=True)
class DocumentContext:
    document_id: uuid.UUID
    title: str
    checksum_sha256: str
    s3_original_key: str
    s3_text_key: str | None


async def get_document_context(*, document_id: uuid.UUID) -> DocumentContext:
    async with worker_session() as session:
        document = await session.get(Document, document_id)
        if document is None:
            msg = f"Document {document_id} not found"
            raise ValueError(msg)
        return DocumentContext(
            document_id=document.id,
            title=document.title,
            checksum_sha256=document.checksum_sha256,
            s3_original_key=document.s3_original_key,
            s3_text_key=document.s3_text_key,
        )


async def save_extracted_pages(
    *,
    document_id: uuid.UUID,
    text_key: str,
    pages: list[tuple[int, str]],
) -> None:
    async with worker_session() as session:
        document = await session.get(Document, document_id)
        if document is None:
            msg = "Document not found during extract"
            raise ValueError(msg)

        document.s3_text_key = text_key
        document.page_count = len(pages)
        await session.execute(
            delete(DocumentPage).where(DocumentPage.document_id == document_id)
        )
        for page_number, text in pages:
            session.add(
                DocumentPage(
                    document_id=document_id,
                    page_number=page_number,
                    text=text,
                    char_count=len(text),
                )
            )
        await session.flush()


async def load_document_pages(*, document_id: uuid.UUID) -> list[tuple[int, str]]:
    async with worker_session() as session:
        pages_stmt = (
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number)
        )
        pages_result = await session.execute(pages_stmt)
        page_rows = list(pages_result.scalars().all())
        return [(page.page_number, page.text) for page in page_rows]
