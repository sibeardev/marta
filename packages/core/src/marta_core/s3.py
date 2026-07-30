"""MinIO / S3 storage client."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast

from aiobotocore.session import get_session

from marta_core.settings import settings


@asynccontextmanager
async def s3_client() -> AsyncIterator[Any]:
    session = get_session()
    async with session.create_client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
        region_name="us-east-1",
    ) as client:
        yield client


async def upload_bytes(*, key: str, content: bytes, content_type: str) -> str:
    async with s3_client() as client:
        await client.put_object(
            Bucket=settings.s3_bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
        )
    return key


async def check_bucket() -> bool:
    async with s3_client() as client:
        await client.head_bucket(Bucket=settings.s3_bucket)
    return True


async def download_bytes(*, key: str) -> bytes:
    async with s3_client() as client:
        response = await client.get_object(Bucket=settings.s3_bucket, Key=key)
        body = response["Body"]
        return cast(bytes, await body.read())
