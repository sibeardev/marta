"""Document chunking task."""

from __future__ import annotations

import hashlib
import logging
import uuid

from marta_db.models import Chunk
from marta_workers.broker import broker
from marta_workers.chunking import chunk_pages, estimate_tokens
from marta_workers.db.chunk import replace_document_chunks
from marta_workers.db.documents import load_document_pages

logger = logging.getLogger(__name__)


@broker.task(retry_on_error=True)
async def chunk_document(*, document_id: str) -> dict[str, str]:
    doc_id = uuid.UUID(document_id)
    page_tuples = await load_document_pages(document_id=doc_id)
    chunk_data = chunk_pages(page_tuples)
    chunks = [
        Chunk(
            document_id=doc_id,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            text=chunk.text,
            token_estimate=estimate_tokens(chunk.text),
            content_hash=hashlib.sha256(chunk.text.encode("utf-8")).hexdigest(),
        )
        for chunk in chunk_data
    ]
    await replace_document_chunks(document_id=doc_id, chunks=chunks)

    logger.info(
        "Chunked document",
        extra={"extra_data": {"document_id": document_id, "chunks": len(chunk_data)}},
    )

    from marta_workers.tasks.embed import embed_document

    await embed_document.kiq(document_id=document_id)
    return {"document_id": document_id}
