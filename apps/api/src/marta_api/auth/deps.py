"""Auth and RBAC FastAPI dependencies."""

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from marta_api.auth.jwt import decode_access_token
from marta_api.dependencies import UserRepositoryDep
from marta_core.enums import UserRole
from marta_db.models import User

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    user_repository: UserRepositoryDep,
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(payload["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise credentials_exception from exc

    user = await user_repository.get_user(id=user_id)
    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_roles(*roles: UserRole) -> Callable[..., User]:
    allowed = {role.value for role in roles}

    def _dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _dependency


CurrentUser = Annotated[User, Depends(get_current_user)]
MemberUser = Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.MEMBER))]
AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
