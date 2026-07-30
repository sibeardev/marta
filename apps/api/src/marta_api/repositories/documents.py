from uuid import UUID

from sqlalchemy import delete, select

from marta_api.db.deps import DbSession
from marta_db.models import Chunk, Document, DocumentPage


class DocumentRepository:
    """Repository for the Document model."""

    def __init__(self, session: DbSession) -> None:
        self._session = session

    async def get_by_id(self, id: UUID) -> Document | None:
        return await self._session.get(Document, id)

    async def get_document(self, **kwargs: object) -> Document | None:
        stmt = select(Document)
        for key, value in kwargs.items():
            stmt = stmt.where(getattr(Document, key) == value)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_documents(self, **kwargs: object) -> list[Document]:
        stmt = select(Document)
        for key, value in kwargs.items():
            stmt = stmt.where(getattr(Document, key) == value)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def create_document(self, document: Document) -> Document:
        self._session.add(document)
        await self._session.flush()
        return document

    async def update_document(self, document: Document) -> Document:
        self._session.add(document)
        await self._session.flush()
        await self._session.refresh(document)
        return document

    async def reset_processing_artifacts(self, document_id: UUID) -> None:
        await self._session.execute(delete(Chunk).where(Chunk.document_id == document_id))
        await self._session.execute(
            delete(DocumentPage).where(DocumentPage.document_id == document_id)
        )
        await self._session.flush()
