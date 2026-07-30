"""Taskiq Redis broker with retry and pipeline failure handling."""

from typing import Any

from taskiq import SmartRetryMiddleware
from taskiq_redis import RedisAsyncResultBackend, RedisStreamBroker

from marta_core.settings import settings
from marta_workers.middleware import PipelineFailureMiddleware

result_backend: RedisAsyncResultBackend[Any] = RedisAsyncResultBackend(
    redis_url=settings.redis_url,
    result_ex_time=3600,
    prefix_str="marta",
)

broker = (
    RedisStreamBroker(
        url=settings.redis_url,
        queue_name="marta.docs",
    )
    .with_result_backend(result_backend)
    .with_middlewares(
        SmartRetryMiddleware(
            default_retry_count=settings.pipeline_retry_count,
            default_retry_label=True,
            default_delay=5,
            use_jitter=True,
            use_delay_exponent=True,
            max_delay_exponent=120,
        ),
        PipelineFailureMiddleware(),
    )
)


async def startup_broker() -> None:
    await broker.startup()


async def shutdown_broker() -> None:
    await broker.shutdown()
