"""Qdrant vector store client."""

from __future__ import annotations

import logging
import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from marta_core.settings import settings

logger = logging.getLogger(__name__)


def _client() -> AsyncQdrantClient:
    return AsyncQdrantClient(url=settings.qdrant_url)


async def ensure_collection() -> None:
    client = _client()
    try:
        collections = await client.get_collections()
        names = {collection.name for collection in collections.collections}
        if settings.qdrant_collection not in names:
            await client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=VectorParams(
                    size=settings.embedding_dim,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("Created Qdrant collection %s", settings.qdrant_collection)
    finally:
        await client.close()


async def delete_document_points(*, document_id: uuid.UUID) -> None:
    client = _client()
    try:
        await client.delete(
            collection_name=settings.qdrant_collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=str(document_id)),
                    ),
                ]
            ),
        )
    finally:
        await client.close()


async def upsert_chunk_points(points: list[PointStruct]) -> None:
    if not points:
        return
    client = _client()
    try:
        await client.upsert(
            collection_name=settings.qdrant_collection,
            points=points,
        )
    finally:
        await client.close()
