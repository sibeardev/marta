"""Persistence helpers for worker page/chunk operations."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select

from marta_db.models import Chunk
from marta_db.session import worker_session


async def replace_document_chunks(
    *,
    document_id: uuid.UUID,
    chunks: list[Chunk],
) -> None:
    async with worker_session() as session:
        await session.execute(delete(Chunk).where(Chunk.document_id == document_id))
        for chunk in chunks:
            session.add(chunk)
        await session.flush()


async def load_document_chunks(*, document_id: uuid.UUID) -> list[Chunk]:
    async with worker_session() as session:
        stmt = (
            select(Chunk)
            .where(Chunk.document_id == document_id)
            .order_by(Chunk.chunk_index)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())
