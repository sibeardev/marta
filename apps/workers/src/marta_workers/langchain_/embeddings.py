"""LangChain Embeddings adapter over Marta's HTTP embedding-service."""

from __future__ import annotations

import asyncio
import concurrent.futures
from collections.abc import Coroutine

from langchain_core.embeddings import Embeddings

from marta_core.embedding_client import embed_texts
from marta_core.enums import EmbedMode


def _run_sync[T](coro: Coroutine[object, object, T]) -> T:
    """Run an async coroutine from sync Embeddings methods."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    # Already inside an event loop — run the coroutine in a worker thread.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


class MartaEmbeddings(Embeddings):
    """Call Marta's embedding-service with E5 passage/query modes.

    Prefer ``aembed_*`` from async Taskiq workers. Sync ``embed_*`` methods
    exist because LangChain's ``Embeddings`` ABC requires them.
    """

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return _run_sync(self.aembed_documents(texts))

    def embed_query(self, text: str) -> list[float]:
        return _run_sync(self.aembed_query(text))

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return await embed_texts(texts, mode=EmbedMode.PASSAGE)

    async def aembed_query(self, text: str) -> list[float]:
        vectors = await embed_texts([text], mode=EmbedMode.QUERY)
        if not vectors:
            msg = "Embedding service returned no vectors for query"
            raise ValueError(msg)
        return vectors[0]
