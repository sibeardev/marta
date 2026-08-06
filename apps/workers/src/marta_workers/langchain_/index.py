"""Index persisted Chunk rows into Qdrant (same payload as legacy embed)."""

from __future__ import annotations

from marta_core.qdrant import (
    delete_document_points,
    ensure_collection,
    upsert_chunk_points,
)
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext
from marta_workers.indexing import build_chunk_points

# Payload keys expected by retrieval (`ContextChunk` / search API).
RETRIEVAL_PAYLOAD_KEYS = frozenset(
    {
        "document_id",
        "chunk_id",
        "page_number",
        "chunk_index",
        "text",
        "document_title",
        "content_hash",
    }
)


async def index_chunks_in_qdrant(
    *,
    chunks: list[Chunk],
    context: DocumentContext,
) -> int:
    """Delete old points for the document, embed chunks, upsert into Qdrant.

    Reuses ``build_chunk_points`` so LangChain ingestion keeps the same payload
    contract as the legacy ``embed_document`` task.
    """
    if not chunks:
        msg = "No chunks found for indexing"
        raise ValueError(msg)

    await ensure_collection()
    await delete_document_points(document_id=context.document_id)
    points = await build_chunk_points(chunks=chunks, context=context)
    await upsert_chunk_points(points)
    return len(points)
