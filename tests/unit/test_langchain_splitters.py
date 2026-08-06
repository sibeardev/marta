"""Unit tests for LangChain structure + token splitters."""

from __future__ import annotations

import pytest
import tiktoken
from langchain_core.documents import Document

from marta_workers.langchain_.splitters import split_documents


def _doc(text: str, *, page: int = 1) -> Document:
    return Document(
        page_content=text,
        metadata={"page_number": page, "page": page},
    )


def test_split_documents_skips_empty_pages() -> None:
    result = split_documents(
        [_doc(""), _doc("   "), _doc("Keep me", page=3)],
        chunk_size_tokens=50,
        chunk_overlap_tokens=5,
    )

    assert len(result) == 1
    assert result[0].page_content == "Keep me"
    assert result[0].metadata["page_number"] == 3


def test_split_documents_preserves_page_metadata() -> None:
    text = "Paragraph one about leave.\n\nParagraph two about sick days."
    result = split_documents(
        [_doc(text, page=2)],
        chunk_size_tokens=256,
        chunk_overlap_tokens=20,
    )

    assert result
    assert all(chunk.metadata["page_number"] == 2 for chunk in result)


def test_split_documents_respects_token_budget() -> None:
    encoding = tiktoken.get_encoding("cl100k_base")
    text = " ".join(f"word{i}" for i in range(200))
    result = split_documents(
        [_doc(text)],
        chunk_size_tokens=40,
        chunk_overlap_tokens=5,
    )

    assert len(result) > 1
    for chunk in result:
        token_count = len(encoding.encode(chunk.page_content))
        assert token_count <= 40


def test_split_documents_prefers_paragraph_boundaries() -> None:
    part_a = "Alpha sentence. " * 20
    part_b = "Bravo sentence. " * 20
    text = f"{part_a.strip()}\n\n{part_b.strip()}"
    result = split_documents(
        [_doc(text)],
        chunk_size_tokens=60,
        chunk_overlap_tokens=0,
    )

    assert len(result) >= 2
    assert any("Alpha" in chunk.page_content for chunk in result)
    assert any("Bravo" in chunk.page_content for chunk in result)
    # Prefer not mixing both paragraphs in the first chunk when overlap is 0.
    first = result[0].page_content
    assert not ("Alpha" in first and "Bravo" in first)


def test_split_documents_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="chunk_overlap_tokens"):
        split_documents(
            [_doc("x")],
            chunk_size_tokens=10,
            chunk_overlap_tokens=10,
        )
