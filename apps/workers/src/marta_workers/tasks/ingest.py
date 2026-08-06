"""LangChain document ingestion task (load → split → persist → index)."""

from __future__ import annotations

import logging
import uuid

from marta_core import s3
from marta_core.enums import DocumentStatus
from marta_workers.broker import broker
from marta_workers.db.chunk import load_document_chunks
from marta_workers.db.documents import get_document_context
from marta_workers.db.status import set_document_status
from marta_workers.langchain_.index import index_chunks_in_qdrant
from marta_workers.langchain_.loaders import load_pdf_documents
from marta_workers.langchain_.persist import persist_chunks, persist_extracted_pages
from marta_workers.langchain_.splitters import split_documents

logger = logging.getLogger(__name__)


@broker.task(retry_on_error=True)
async def ingest_document(*, document_id: str) -> dict[str, str]:
    """Run the full LangChain ingestion pipeline for one document."""
    doc_id = uuid.UUID(document_id)
    context = await get_document_context(document_id=doc_id)
    await set_document_status(document_id=doc_id, status=DocumentStatus.PROCESSING)

    pdf_bytes = await s3.download_bytes(key=context.s3_original_key)
    page_documents = load_pdf_documents(pdf_bytes, source=context.title)

    full_text = "\n\n".join(
        document.page_content for document in page_documents if document.page_content
    )
    text_key = context.s3_original_key.rsplit("/", 1)[0] + "/extracted.txt"
    await s3.upload_bytes(
        key=text_key,
        content=full_text.encode("utf-8"),
        content_type="text/plain; charset=utf-8",
    )
    await persist_extracted_pages(
        document_id=doc_id,
        text_key=text_key,
        page_documents=page_documents,
    )

    chunk_documents = split_documents(page_documents)
    await persist_chunks(document_id=doc_id, chunk_documents=chunk_documents)
    # Reload after flush so UUID defaults (id, qdrant_point_id) are present.
    chunks = await load_document_chunks(document_id=doc_id)
    points = await index_chunks_in_qdrant(chunks=chunks, context=context)

    await set_document_status(document_id=doc_id, status=DocumentStatus.READY)
    logger.info(
        "LangChain ingestion completed",
        extra={
            "extra_data": {
                "document_id": document_id,
                "pages": len(page_documents),
                "chunks": len(chunks),
                "points": points,
            }
        },
    )
    return {"document_id": document_id}
