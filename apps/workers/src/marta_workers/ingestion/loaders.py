"""Load PDF bytes into LangChain Documents via PyMuPDF."""

from __future__ import annotations

import re

import fitz
from langchain_core.documents import Document


def clean_text(text: str) -> str:
    normalized = text.replace("\x00", " ")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def load_pdf_documents(
    pdf_bytes: bytes,
    *,
    source: str | None = None,
) -> list[Document]:
    """Extract one LangChain ``Document`` per PDF page from in-memory bytes.

    Metadata:
    - ``page_number``: 1-based page index (Marta / citations)
    - ``page``: same 1-based index (LangChain-friendly alias)
    - ``source``: optional filename or S3 key
    - ``total_pages``: page count of the PDF
    """
    if not pdf_bytes:
        msg = "PDF bytes are empty"
        raise ValueError(msg)

    pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        total_pages = len(pdf_doc)
        documents: list[Document] = []
        for index in range(total_pages):
            page = pdf_doc.load_page(index)
            raw_text = page.get_text("text")
            if not isinstance(raw_text, str):
                msg = "PyMuPDF returned non-text content for page extraction"
                raise TypeError(msg)

            page_number = index + 1
            metadata: dict[str, str | int] = {
                "page_number": page_number,
                "page": page_number,
                "total_pages": total_pages,
            }
            if source is not None:
                metadata["source"] = source

            documents.append(
                Document(page_content=clean_text(raw_text), metadata=metadata)
            )
        return documents
    finally:
        pdf_doc.close()


def documents_to_pages(documents: list[Document]) -> list[tuple[int, str]]:
    """Map page Documents to ``(page_number, text)`` for PostgreSQL helpers."""
    pages: list[tuple[int, str]] = []
    for document in documents:
        page_number = document.metadata.get("page_number")
        if not isinstance(page_number, int):
            msg = "Document metadata is missing integer page_number"
            raise ValueError(msg)
        pages.append((page_number, document.page_content))
    return pages
