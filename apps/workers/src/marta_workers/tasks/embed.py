"""Embed chunks and index them in Qdrant."""

from __future__ import annotations

import logging
import uuid

from marta_core.enums import DocumentStatus
from marta_core.qdrant import (
    delete_document_points,
    ensure_collection,
    upsert_chunk_points,
)
from marta_workers.broker import broker
from marta_workers.db.chunk import load_document_chunks
from marta_workers.db.documents import get_document_context
from marta_workers.db.status import set_document_status
from marta_workers.indexing import build_chunk_points

logger = logging.getLogger(__name__)


@broker.task(retry_on_error=True)
async def embed_document(*, document_id: str) -> dict[str, str]:
    doc_id = uuid.UUID(document_id)
    context = await get_document_context(document_id=doc_id)

    await ensure_collection()
    await delete_document_points(document_id=doc_id)
    chunks = await load_document_chunks(document_id=doc_id)
    if not chunks:
        msg = "No chunks found for indexing"
        raise ValueError(msg)

    points = await build_chunk_points(chunks=chunks, context=context)
    await upsert_chunk_points(points)
    await set_document_status(document_id=doc_id, status=DocumentStatus.READY)

    logger.info(
        "Indexed document in Qdrant",
        extra={"extra_data": {"document_id": document_id, "points": len(points)}},
    )
    return {"document_id": document_id}
