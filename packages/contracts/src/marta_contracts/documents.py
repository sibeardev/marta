import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from marta_core.enums import DocumentStatus


class DocumentResponse(BaseModel):
    id: uuid.UUID
    title: str
    status: DocumentStatus
    mime_type: str
    created_at: datetime
    error_message: str | None = None
    task_id: str | None = None


class SSEStatusEvent(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
