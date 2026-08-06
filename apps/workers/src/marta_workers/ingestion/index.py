"""Index persisted Chunk rows into Qdrant (same payload as legacy embed)."""

from __future__ import annotations

from marta_core.embedding_client import embed_texts
from marta_core.enums import EmbedMode
from marta_core.qdrant import (
    PointStruct,
    delete_document_points,
    ensure_collection,
    upsert_chunk_points,
)
from marta_core.settings import settings
from marta_db.models import Chunk
from marta_workers.db.documents import DocumentContext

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


async def build_chunk_points(
    *,
    chunks: list[Chunk],
    context: DocumentContext,
) -> list[PointStruct]:
    points: list[PointStruct] = []
    batch_size = settings.embedding_batch_size
    for offset in range(0, len(chunks), batch_size):
        batch = chunks[offset : offset + batch_size]
        vectors = await embed_texts(
            [chunk.text for chunk in batch], mode=EmbedMode.PASSAGE
        )
        if len(vectors) != len(batch):
            msg = "Embedding service returned unexpected vector count"
            raise ValueError(msg)
        for chunk, vector in zip(batch, vectors, strict=True):
            if len(vector) != settings.embedding_dim:
                msg = "Embedding vector has unexpected dimension"
                raise ValueError(msg)
            points.append(
                PointStruct(
                    id=str(chunk.qdrant_point_id),
                    vector=vector,
                    payload={
                        "document_id": str(context.document_id),
                        "chunk_id": str(chunk.id),
                        "page_number": chunk.page_number,
                        "chunk_index": chunk.chunk_index,
                        "text": chunk.text,
                        "document_title": context.title,
                        "content_hash": chunk.content_hash,
                    },
                )
            )
    return points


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
