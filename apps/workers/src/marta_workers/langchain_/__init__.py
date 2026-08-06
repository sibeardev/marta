"""LangChain adapters for Marta document ingestion."""

from marta_workers.langchain_.embeddings import MartaEmbeddings
from marta_workers.langchain_.index import index_chunks_in_qdrant
from marta_workers.langchain_.loaders import documents_to_pages, load_pdf_documents
from marta_workers.langchain_.persist import (
    chunks_from_documents,
    persist_chunks,
    persist_extracted_pages,
)
from marta_workers.langchain_.splitters import split_documents

__all__ = [
    "MartaEmbeddings",
    "chunks_from_documents",
    "documents_to_pages",
    "index_chunks_in_qdrant",
    "load_pdf_documents",
    "persist_chunks",
    "persist_extracted_pages",
    "split_documents",
]
