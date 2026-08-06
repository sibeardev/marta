"""Unit tests for LangChain PDF loader."""

from __future__ import annotations

import fitz
import pytest
from langchain_core.documents import Document

from marta_workers.langchain_.loaders import documents_to_pages, load_pdf_documents


def _pdf_bytes(*page_texts: str) -> bytes:
    doc = fitz.open()
    try:
        for text in page_texts:
            page = doc.new_page()
            page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


def test_load_pdf_documents_one_page_per_document() -> None:
    documents = load_pdf_documents(
        _pdf_bytes("Policy text", "Leave policy"),
        source="policy.pdf",
    )

    assert len(documents) == 2
    assert "Policy text" in documents[0].page_content
    assert "Leave policy" in documents[1].page_content
    assert documents[0].metadata["page_number"] == 1
    assert documents[0].metadata["page"] == 1
    assert documents[1].metadata["page_number"] == 2
    assert documents[0].metadata["total_pages"] == 2
    assert documents[0].metadata["source"] == "policy.pdf"


def test_load_pdf_documents_rejects_empty_bytes() -> None:
    with pytest.raises(ValueError, match="empty"):
        load_pdf_documents(b"")


def test_documents_to_pages_preserves_order() -> None:
    documents = [
        Document(page_content="a", metadata={"page_number": 1}),
        Document(page_content="b", metadata={"page_number": 2}),
    ]

    assert documents_to_pages(documents) == [(1, "a"), (2, "b")]


def test_documents_to_pages_requires_page_number() -> None:
    with pytest.raises(ValueError, match="page_number"):
        documents_to_pages([Document(page_content="x", metadata={})])
