"""PDF text extraction task."""

from __future__ import annotations

import logging
import uuid

import fitz

from marta_core import s3
from marta_core.enums import DocumentStatus
from marta_workers.broker import broker
from marta_workers.chunking import clean_text
from marta_workers.db.documents import get_document_context, save_extracted_pages
from marta_workers.db.status import set_document_status

logger = logging.getLogger(__name__)


def _extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        pages: list[tuple[int, str]] = []
        for index in range(len(pdf_doc)):
            page = pdf_doc.load_page(index)
            raw_text = page.get_text("text")
            if not isinstance(raw_text, str):
                msg = "PyMuPDF returned non-text content for page extraction"
                raise TypeError(msg)
            text = clean_text(raw_text)
            pages.append((index + 1, text))
        return pages
    finally:
        pdf_doc.close()


@broker.task(retry_on_error=True)
async def extract_document(*, document_id: str) -> dict[str, str]:
    doc_id = uuid.UUID(document_id)
    context = await get_document_context(document_id=doc_id)
    await set_document_status(document_id=doc_id, status=DocumentStatus.PROCESSING)

    pdf_bytes = await s3.download_bytes(key=context.s3_original_key)
    pages = _extract_pages(pdf_bytes)

    full_text = "\n\n".join(text for _, text in pages if text)
    text_key = context.s3_original_key.rsplit("/", 1)[0] + "/extracted.txt"
    await s3.upload_bytes(
        key=text_key,
        content=full_text.encode("utf-8"),
        content_type="text/plain; charset=utf-8",
    )
    await save_extracted_pages(document_id=doc_id, text_key=text_key, pages=pages)

    logger.info(
        "Extracted document text",
        extra={"extra_data": {"document_id": document_id, "pages": len(pages)}},
    )

    from marta_workers.tasks.chunk import chunk_document

    await chunk_document.kiq(document_id=document_id)
    return {"document_id": document_id}
