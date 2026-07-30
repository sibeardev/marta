from uuid import UUID

from sqlalchemy import select

from marta_api.db.deps import DbSession
from marta_db.models import User


class UserRepository:
    """Repository for the User model."""

    def __init__(self, session: DbSession) -> None:
        self._session = session

    async def get_by_id(self, id: UUID) -> User | None:
        return await self._session.get(User, id)

    async def get_user(self, **kwargs: object) -> User | None:
        stmt = select(User)
        for key, value in kwargs.items():
            stmt = stmt.where(getattr(User, key) == value)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
