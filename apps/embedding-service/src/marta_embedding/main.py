"""Embedding service — multilingual-e5-small."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from marta_embedding.model import embedding_service
from marta_embedding.routers import embed, health


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:  # noqa: RUF029
    embedding_service.load()
    yield


app = FastAPI(title="Marta Embedding Service", version="0.1.0", lifespan=lifespan)

app.include_router(health.router)
app.include_router(embed.router)

Instrumentator().instrument(app).expose(app, endpoint="/metrics")
