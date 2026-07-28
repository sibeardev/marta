from __future__ import annotations

import logging
import uuid
from typing import Protocol

from marta_workers.tasks.extract import extract_document

logger = logging.getLogger(__name__)


class DocumentPipeline(Protocol):
    async def start(self, *, document_id: uuid.UUID) -> str: ...


class LocalDocumentPipeline:
    async def start(self, *, document_id: uuid.UUID) -> str:
        logger.info(
            "Pipeline enqueued",
            extra={"extra_data": {"document_id": str(document_id)}},
        )
        task = await extract_document.kiq(document_id=str(document_id))
        return task.task_id


def get_document_pipeline() -> DocumentPipeline:
    return LocalDocumentPipeline()
