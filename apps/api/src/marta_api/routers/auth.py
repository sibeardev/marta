"""Auth routes."""

from fastapi import APIRouter, HTTPException, status

from marta_api.auth.deps import CurrentUser
from marta_api.auth.jwt import create_access_token
from marta_api.auth.passwords import verify_password
from marta_api.dependencies import UserRepositoryDep
from marta_contracts.auth import LoginRequest, TokenResponse, UserInfo
from marta_core.enums import UserRole

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    user_repo: UserRepositoryDep,
) -> TokenResponse:
    user = await user_repo.get_user(email=body.email)
    if (
        user is None
        or not user.is_active
        or not verify_password(body.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        user_id=user.id,
        role=user.role,
        email=user.email,
    )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserInfo)
async def me(user: CurrentUser) -> UserInfo:
    return UserInfo(
        id=user.id,
        email=user.email,
        role=UserRole(user.role),
    )
