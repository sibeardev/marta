"""Embedding endpoint."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException, status

from marta_contracts.embeddings import EmbedRequest, EmbedResponse
from marta_embedding.model import embedding_service

router = APIRouter(tags=["embed"])


@router.post("/embed", response_model=EmbedResponse)
async def embed(request: EmbedRequest) -> EmbedResponse:
    if not embedding_service.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Embedding model is not loaded",
        )
    try:
        embeddings = await asyncio.to_thread(
            embedding_service.encode, request.texts, mode=request.mode
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return EmbedResponse(
        embeddings=embeddings,
        model_name=embedding_service.model_name,
    )
