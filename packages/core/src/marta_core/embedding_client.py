"""HTTP client for embedding-service."""

from __future__ import annotations

import httpx

from marta_contracts.embeddings import EmbedRequest, EmbedResponse
from marta_core.enums import EmbedMode
from marta_core.settings import settings


async def embed_texts(texts: list[str], *, mode: EmbedMode) -> list[list[float]]:
    payload = EmbedRequest(texts=texts, mode=mode)
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.embedding_service_url}/embed",
            json=payload.model_dump(),
        )
        response.raise_for_status()
        data = EmbedResponse.model_validate(response.json())
    return data.embeddings
