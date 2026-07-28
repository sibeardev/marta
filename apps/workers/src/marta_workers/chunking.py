"""Text chunking utilities."""

from __future__ import annotations

import re
from dataclasses import dataclass

from marta_core.settings import settings


@dataclass(frozen=True, slots=True)
class TextChunk:
    page_number: int
    chunk_index: int
    text: str


def clean_text(text: str) -> str:
    normalized = text.replace("\x00", " ")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def chunk_pages(
    pages: list[tuple[int, str]],
    *,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[TextChunk]:
    size = settings.chunk_size if chunk_size is None else chunk_size
    chunk_overlap = settings.chunk_overlap if overlap is None else overlap
    if chunk_overlap >= size:
        msg = "chunk_overlap must be smaller than chunk_size"
        raise ValueError(msg)

    chunks: list[TextChunk] = []
    chunk_index = 0

    for page_number, page_text in pages:
        cleaned = clean_text(page_text)
        if not cleaned:
            continue

        start = 0
        while start < len(cleaned):
            end = min(start + size, len(cleaned))
            piece = cleaned[start:end].strip()
            if piece:
                chunks.append(
                    TextChunk(
                        page_number=page_number,
                        chunk_index=chunk_index,
                        text=piece,
                    )
                )
                chunk_index += 1
            if end >= len(cleaned):
                break
            start = max(end - chunk_overlap, start + 1)

    return chunks


# TODO: Implement token estimation
def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)
