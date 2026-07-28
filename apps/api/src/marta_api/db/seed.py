"""Idempotent seed data for local/demo users."""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marta_api.auth.passwords import hash_password
from marta_core.enums import UserRole
from marta_db.models import User

logger = logging.getLogger(__name__)

SEED_USERS = (
    ("admin@example.com", "admin123", UserRole.ADMIN),
    ("member@example.com", "member123", UserRole.MEMBER),
    ("viewer@example.com", "viewer123", UserRole.VIEWER),
)


async def seed_demo_data(session: AsyncSession) -> None:
    for email, password, role in SEED_USERS:
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            continue
        session.add(
            User(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password(password),
                role=role.value,
                is_active=True,
            )
        )
        logger.info(
            "Seeded user", extra={"extra_data": {"email": email, "role": role.value}}
        )

    await session.commit()
