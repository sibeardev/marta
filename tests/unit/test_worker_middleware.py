"""Unit tests for worker pipeline failure middleware."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from taskiq.message import TaskiqMessage
from taskiq.result import TaskiqResult

from marta_core.enums import DocumentStatus
from marta_core.settings import settings
from marta_workers.middleware import PipelineFailureMiddleware


def _message(
    *,
    document_id: str | None,
    retries: int,
    max_retries: int | None = None,
) -> TaskiqMessage:
    labels: dict[str, object] = {"_retries": str(retries)}
    if max_retries is not None:
        labels["max_retries"] = str(max_retries)
    kwargs: dict[str, object] = {}
    if document_id is not None:
        kwargs["document_id"] = document_id
    return TaskiqMessage(
        task_id="task-1",
        task_name="ingest_document",
        labels=labels,
        args=[],
        kwargs=kwargs,
    )


def _result(exc: BaseException) -> TaskiqResult[None]:
    return TaskiqResult(
        is_err=True,
        return_value=None,
        execution_time=0.1,
        error=exc,
    )


@pytest.mark.asyncio
async def test_middleware_ignores_retryable_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "pipeline_retry_count", 5)
    set_status = AsyncMock()
    middleware = PipelineFailureMiddleware()
    document_id = str(uuid.uuid4())

    with patch("marta_workers.middleware.set_document_status", new=set_status):
        await middleware.on_error(
            _message(document_id=document_id, retries=1),
            _result(RuntimeError("temporary")),
            RuntimeError("temporary"),
        )

    set_status.assert_not_awaited()


@pytest.mark.asyncio
async def test_middleware_marks_failed_after_retries_exhausted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "pipeline_retry_count", 5)
    set_status = AsyncMock()
    middleware = PipelineFailureMiddleware()
    document_id = uuid.uuid4()

    with patch("marta_workers.middleware.set_document_status", new=set_status):
        await middleware.on_error(
            _message(document_id=str(document_id), retries=4),
            _result(ValueError("boom")),
            ValueError("boom"),
        )

    set_status.assert_awaited_once()
    kwargs = set_status.await_args.kwargs
    assert kwargs["document_id"] == document_id
    assert kwargs["status"] == DocumentStatus.FAILED
    assert kwargs["error_message"].startswith("ValueError: boom")


@pytest.mark.asyncio
async def test_middleware_skips_when_document_id_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "pipeline_retry_count", 1)
    set_status = AsyncMock()
    middleware = PipelineFailureMiddleware()

    with patch("marta_workers.middleware.set_document_status", new=set_status):
        await middleware.on_error(
            _message(document_id=None, retries=0, max_retries=1),
            _result(RuntimeError("boom")),
            RuntimeError("boom"),
        )

    set_status.assert_not_awaited()
