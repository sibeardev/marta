"""Taskiq middleware for pipeline failure handling."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from taskiq import TaskiqMiddleware
from taskiq.message import TaskiqMessage
from taskiq.result import TaskiqResult

from marta_core.enums import DocumentStatus
from marta_core.settings import settings
from marta_workers.db.status import set_document_status

logger = logging.getLogger(__name__)


class PipelineFailureMiddleware(TaskiqMiddleware):
    """Mark document as failed after retries are exhausted."""

    async def on_error(
        self,
        message: TaskiqMessage,
        result: TaskiqResult[Any],
        exception: BaseException,
    ) -> None:
        retries = int(message.labels.get("_retries", 0)) + 1
        max_retries = int(
            message.labels.get("max_retries", settings.pipeline_retry_count)
        )
        if retries < max_retries:
            return

        document_id = message.kwargs.get("document_id")
        if not document_id:
            return

        safe_error = f"{type(exception).__name__}: {exception}"
        await set_document_status(
            document_id=uuid.UUID(document_id),
            status=DocumentStatus.FAILED,
            error_message=safe_error[:2000],
        )
        logger.error(
            "Pipeline stage failed permanently",
            extra={
                "extra_data": {
                    "task": message.task_name,
                    "document_id": document_id,
                    "error": safe_error,
                }
            },
        )
