"""Embedding service — multilingual-e5-small."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from prometheus_fastapi_instrumentator import Instrumentator

from marta_contracts.embeddings import EmbedRequest, EmbedResponse
from marta_embedding.model import embedding_service


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:  # noqa: RUF029
    embedding_service.load()
    yield


app = FastAPI(title="Marta Embedding Service", version="0.1.0", lifespan=lifespan)
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


@app.get("/health")
async def health() -> dict[str, str | int | bool | None]:
    return {
        "status": "ok" if embedding_service.is_loaded else "starting",
        "model": embedding_service.model_name,
        "dim": embedding_service.dim,
        "loaded": embedding_service.is_loaded,
    }


@app.post("/embed", response_model=EmbedResponse)
async def embed(request: EmbedRequest) -> EmbedResponse:
    if not embedding_service.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Embedding model is not loaded",
        )

    try:
        embeddings = await asyncio.to_thread(
            embedding_service.encode_passages,
            request.texts,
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
