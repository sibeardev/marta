"""Register all Taskiq pipeline tasks."""

from marta_workers.tasks.chunk import chunk_document
from marta_workers.tasks.embed import embed_document
from marta_workers.tasks.extract import extract_document

__all__ = [
    "chunk_document",
    "embed_document",
    "extract_document",
]
