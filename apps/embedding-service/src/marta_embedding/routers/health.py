"""Health probe for embedding service."""

from fastapi import APIRouter

from marta_embedding.model import embedding_service

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str | int | bool | None]:
    return {
        "status": "ok" if embedding_service.is_loaded else "starting",
        "model": embedding_service.model_name,
        "dim": embedding_service.dim,
        "loaded": embedding_service.is_loaded,
    }
