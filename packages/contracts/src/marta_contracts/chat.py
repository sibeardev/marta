import uuid
from typing import Literal

from pydantic import BaseModel


class ContextChunk(BaseModel):
    text: str
    document_id: uuid.UUID
    document_title: str | None
    page_number: int | None
    chunk_index: int
    score: float


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class ChatStreamRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []
    context: list[ContextChunk] = []  # RAG chunks от API


class ChatStreamEvent(BaseModel):
    type: Literal["token", "citation", "done", "error"]
    content: str | None = None
    citations: list[ContextChunk] | None = None
