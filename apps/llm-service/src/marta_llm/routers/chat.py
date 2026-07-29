"""Chat endpoints for LLM service."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["chat"])


@router.post("/chat/stream")
async def chat_stream() -> dict[str, str]:
    return {"status": "not_implemented", "detail": "Available in stage 3"}
