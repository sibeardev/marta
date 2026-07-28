"""LLM service stub (Ollama proxy in stage 3)."""

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Marta LLM Service", version="0.1.0")
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat/stream")
async def chat_stream() -> dict[str, str]:
    return {"status": "not_implemented", "detail": "Available in stage 3"}
