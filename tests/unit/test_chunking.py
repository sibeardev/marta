"""Unit tests for text chunking."""

import pytest

from marta_workers.chunking import chunk_pages, clean_text, estimate_tokens


def test_clean_text_normalizes_whitespace() -> None:
    assert clean_text("hello   world\n\n\n\npage") == "hello world\n\npage"


def test_clean_text_strips_null_bytes() -> None:
    assert clean_text("hello\x00world") == "hello world"


def test_chunk_pages_with_overlap() -> None:
    text = "a" * 1000
    chunks = chunk_pages([(1, text)], chunk_size=800, overlap=100)

    assert len(chunks) == 2
    assert chunks[0].chunk_index == 0
    assert chunks[1].chunk_index == 1
    assert len(chunks[0].text) == 800
    assert len(chunks[1].text) == 300


def test_chunk_pages_skips_empty_pages() -> None:
    chunks = chunk_pages([(1, "   "), (2, "hello")], chunk_size=800, overlap=100)

    assert len(chunks) == 1
    assert chunks[0].page_number == 2
    assert chunks[0].text == "hello"


def test_chunk_pages_keeps_global_chunk_index() -> None:
    chunks = chunk_pages(
        [(1, "a" * 10), (2, "b" * 10)],
        chunk_size=10,
        overlap=0,
    )

    assert [chunk.chunk_index for chunk in chunks] == [0, 1]
    assert [chunk.page_number for chunk in chunks] == [1, 2]


def test_chunk_pages_rejects_overlap_gte_size() -> None:
    with pytest.raises(ValueError, match="chunk_overlap"):
        chunk_pages([(1, "hello")], chunk_size=10, overlap=10)


def test_estimate_tokens_is_positive() -> None:
    assert estimate_tokens("hello world") >= 1
    assert estimate_tokens("") == 1
