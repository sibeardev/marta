from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from marta_db.session import get_db

DbSession = Annotated[AsyncSession, Depends(get_db)]
