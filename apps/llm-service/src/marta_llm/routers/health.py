"""Health probe for LLM service."""

from __future__ import annotations

from fastapi import APIRouter

from marta_llm.ollama_client import check_health

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str | bool]:
    probe = await check_health()
    ollama_reachable = bool(probe["ollama_reachable"])
    model_available = bool(probe["model_available"])

    if ollama_reachable and model_available:
        status = "ok"
    elif ollama_reachable:
        status = "degraded"
    else:
        status = "unavailable"

    return {
        "status": status,
        "model": str(probe["model"]),
        "ollama_reachable": ollama_reachable,
        "model_available": model_available,
    }
