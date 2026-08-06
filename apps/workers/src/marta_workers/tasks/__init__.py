"""Register all Taskiq pipeline tasks."""

from marta_workers.tasks.ingest import ingest_document

__all__ = [
    "ingest_document",
]
