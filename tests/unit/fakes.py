"""In-memory fakes for API unit tests."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from marta_api.repositories.documents import DocumentRepository
from marta_api.repositories.users import UserRepository
from marta_api.services.pipeline import DocumentPipeline
from marta_db.models import Document, User


class FakeUserRepository(UserRepository):
    def __init__(self, users: list[User]) -> None:
        self._users = users

    async def get_user(self, **kwargs: Any) -> User | None:
        for user in self._users:
            if all(getattr(user, key) == value for key, value in kwargs.items()):
                return user
        return None


class FakeDocumentRepository(DocumentRepository):
    def __init__(self, documents: list[Document] | None = None) -> None:
        self.documents = list(documents or [])
        self.created: list[Document] = []
        self.reset_ids: list[str] = []

    async def get_document(self, **kwargs: Any) -> Document | None:
        for document in self.documents:
            if all(getattr(document, key) == value for key, value in kwargs.items()):
                return document
        return None

    async def get_documents(self, **kwargs: Any) -> list[Document]:
        return [
            document
            for document in self.documents
            if all(getattr(document, key) == value for key, value in kwargs.items())
        ]

    async def create_document(self, document: Document) -> Document:
        if getattr(document, "created_at", None) is None:
            document.created_at = datetime.now(UTC)
        self.documents.append(document)
        self.created.append(document)
        return document

    async def update_document(self, document: Document) -> Document:
        return document

    async def reset_processing_artifacts(self, document_id) -> None:
        self.reset_ids.append(str(document_id))


class FakeDocumentPipelineStarter(DocumentPipeline):
    def __init__(self, task_id: str = "task-1") -> None:
        self.task_id = task_id
        self.started_ids: list[UUID] = []

    async def start(self, *, document_id: UUID) -> str:
        self.started_ids.append(document_id)
        return self.task_id
