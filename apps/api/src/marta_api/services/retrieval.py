"""Retrieve relevant document chunks for a user query."""

from __future__ import annotations

import logging

from pydantic import ValidationError
from qdrant_client.models import ScoredPoint

from marta_contracts.chat import ContextChunk
from marta_core.embedding_client import embed_texts
from marta_core.enums import EmbedMode
from marta_core.qdrant import search_similar_chunks
from marta_core.settings import settings

logger = logging.getLogger(__name__)


async def retrieve_context(
    query: str,
    *,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> list[ContextChunk]:
    limit = top_k if top_k is not None else settings.retrieval_top_k
    threshold = (
        score_threshold
        if score_threshold is not None
        else settings.retrieval_score_threshold
    )

    vectors = await embed_texts([query], mode=EmbedMode.QUERY)
    if not vectors:
        msg = "Embedding service returned no vectors for query"
        raise ValueError(msg)

    points = await search_similar_chunks(
        query_vector=vectors[0],
        limit=limit,
        score_threshold=threshold,
    )
    chunks = [_to_context_chunk(point) for point in points]
    return [chunk for chunk in chunks if chunk is not None]


def _to_context_chunk(point: ScoredPoint) -> ContextChunk | None:
    payload = point.payload or {}
    try:
        return ContextChunk.model_validate(
            {
                "text": payload.get("text"),
                "document_id": payload.get("document_id"),
                "document_title": payload.get("document_title"),
                "page_number": payload.get("page_number"),
                "chunk_index": payload.get("chunk_index"),
                "score": point.score,
            }
        )
    except ValidationError as exc:
        logger.warning(
            "Skipping Qdrant point with invalid payload",
            extra={"extra_data": {"point_id": point.id, "error": str(exc)}},
        )
        return None
