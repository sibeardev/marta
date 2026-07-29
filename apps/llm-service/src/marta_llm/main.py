"""LLM service — Ollama proxy."""

from __future__ import annotations

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from marta_llm.routers import chat, health

app = FastAPI(title="Marta LLM Service", version="0.1.0")

app.include_router(health.router)
app.include_router(chat.router)

Instrumentator().instrument(app).expose(app, endpoint="/metrics")
