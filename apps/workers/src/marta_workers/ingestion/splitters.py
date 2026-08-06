"""Two-stage LangChain text splitting: structure, then token size."""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from marta_core.settings import settings

# Coarse character window for structure pass (paragraphs / sentences first).
# Token pass enforces the real size via tiktoken.
_STRUCTURE_CHUNK_SIZE_CHARS = 4000

_STRUCTURE_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

# Approximate token budget for E5/Qwen until we wire the E5 tokenizer directly.
# cl100k_base is close enough for chunk sizing; embedding-service still uses E5.
_TIKTOKEN_ENCODING = "cl100k_base"


def split_documents(
    documents: list[Document],
    *,
    chunk_size_tokens: int | None = None,
    chunk_overlap_tokens: int | None = None,
) -> list[Document]:
    """Split page Documents with structure-aware, then token-aware splitters."""
    size = settings.chunk_size_tokens if chunk_size_tokens is None else chunk_size_tokens
    overlap = (
        settings.chunk_overlap_tokens
        if chunk_overlap_tokens is None
        else chunk_overlap_tokens
    )
    if overlap >= size:
        msg = "chunk_overlap_tokens must be smaller than chunk_size_tokens"
        raise ValueError(msg)

    non_empty = [doc for doc in documents if doc.page_content.strip()]
    if not non_empty:
        return []

    structure_splitter = RecursiveCharacterTextSplitter(
        separators=_STRUCTURE_SEPARATORS,
        chunk_size=_STRUCTURE_CHUNK_SIZE_CHARS,
        chunk_overlap=0,
    )
    sections = structure_splitter.split_documents(non_empty)

    token_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name=_TIKTOKEN_ENCODING,
        chunk_size=size,
        chunk_overlap=overlap,
        separators=_STRUCTURE_SEPARATORS,
    )
    return token_splitter.split_documents(sections)
