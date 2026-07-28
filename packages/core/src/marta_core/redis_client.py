"""Shared Redis client for API and workers."""

from functools import lru_cache

import redis.asyncio as redis

from marta_core.settings import settings


@lru_cache(maxsize=1)
def get_redis() -> redis.Redis:
    return redis.from_url(
        settings.redis_url,
        decode_responses=True,
        max_connections=20,
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
        retry_on_timeout=True,
    )


async def close_redis() -> None:
    client = get_redis()
    await client.aclose()
    get_redis.cache_clear()
