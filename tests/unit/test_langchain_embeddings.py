"""Unit tests for MartaEmbeddings LangChain adapter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from marta_core.enums import EmbedMode
from marta_workers.langchain_.embeddings import MartaEmbeddings


@pytest.mark.asyncio
async def test_aembed_documents_uses_passage_mode() -> None:
    embeddings = MartaEmbeddings()
    vectors = [[0.1, 0.2], [0.3, 0.4]]

    with patch(
        "marta_workers.langchain_.embeddings.embed_texts",
        new=AsyncMock(return_value=vectors),
    ) as embed:
        result = await embeddings.aembed_documents(["a", "b"])

    assert result == vectors
    embed.assert_awaited_once_with(["a", "b"], mode=EmbedMode.PASSAGE)


@pytest.mark.asyncio
async def test_aembed_documents_empty_list_skips_http() -> None:
    embeddings = MartaEmbeddings()

    with patch(
        "marta_workers.langchain_.embeddings.embed_texts",
        new=AsyncMock(),
    ) as embed:
        result = await embeddings.aembed_documents([])

    assert result == []
    embed.assert_not_awaited()


@pytest.mark.asyncio
async def test_aembed_query_uses_query_mode() -> None:
    embeddings = MartaEmbeddings()
    vector = [0.5, 0.6]

    with patch(
        "marta_workers.langchain_.embeddings.embed_texts",
        new=AsyncMock(return_value=[vector]),
    ) as embed:
        result = await embeddings.aembed_query("отпуск")

    assert result == vector
    embed.assert_awaited_once_with(["отпуск"], mode=EmbedMode.QUERY)


@pytest.mark.asyncio
async def test_aembed_query_raises_when_empty_response() -> None:
    embeddings = MartaEmbeddings()

    with (
        patch(
            "marta_workers.langchain_.embeddings.embed_texts",
            new=AsyncMock(return_value=[]),
        ),
        pytest.raises(ValueError, match="no vectors"),
    ):
        await embeddings.aembed_query("x")


def test_embed_documents_sync_wrapper() -> None:
    embeddings = MartaEmbeddings()
    vectors = [[0.1, 0.2]]

    with patch(
        "marta_workers.langchain_.embeddings.embed_texts",
        new=AsyncMock(return_value=vectors),
    ) as embed:
        result = embeddings.embed_documents(["doc"])

    assert result == vectors
    embed.assert_awaited_once_with(["doc"], mode=EmbedMode.PASSAGE)
