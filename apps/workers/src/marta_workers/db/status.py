"""Document status updates and SSE pub/sub."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from marta_contracts.documents import SSEStatusEvent
from marta_core.enums import DocumentStatus
from marta_core.redis_client import get_redis
from marta_db.models import Document
from marta_db.session import worker_session

logger = logging.getLogger(__name__)


async def _publish_status(document_id: uuid.UUID, event: SSEStatusEvent) -> None:
    redis_client = get_redis()
    await redis_client.publish(
        f"doc:{document_id}:status",
        event.model_dump_json(),
    )


async def set_document_status(
    *,
    document_id: uuid.UUID,
    status: DocumentStatus,
    error_message: str | None = None,
) -> None:
    async with worker_session() as session:
        document = await session.get(Document, document_id)
        if document is None:
            msg = f"Document {document_id} not found"
            raise ValueError(msg)
        document.status = status.value
        document.error_message = error_message
        await session.flush()

        event = SSEStatusEvent(
            document_id=document_id,
            status=status,
            error=error_message,
            timestamp=datetime.now(tz=UTC),
        )
        await _publish_status(document_id, event)

    logger.info(
        "Document status updated",
        extra={
            "extra_data": {
                "document_id": str(document_id),
                "status": status.value,
            }
        },
    )
