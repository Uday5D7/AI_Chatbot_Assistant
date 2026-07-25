"""Authentication endpoints: register, login, get current profile."""
from fastapi import APIRouter, Depends

from app.models.user import UserCreate, UserLogin, UserPublic, Token
from app.services import auth_service
from app.utils.security import create_access_token
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _to_public(user) -> UserPublic:
    return UserPublic(
        id=user.id,
        name=user.name,
        email=user.email,
        theme=user.theme,
        favorite_language=user.favorite_language,
        created_at=user.created_at,
    )


@router.post("/register", response_model=Token, status_code=201)
async def register(payload: UserCreate):
    user = await auth_service.create_user(payload)
    token = create_access_token(subject=user.id)
    return Token(access_token=token, user=_to_public(user))


@router.post("/login", response_model=Token)
async def login(payload: UserLogin):
    user = await auth_service.authenticate_user(payload.email, payload.password)
    token = create_access_token(subject=user.id)
    return Token(access_token=token, user=_to_public(user))


@router.get("/me", response_model=UserPublic)
async def me(current_user=Depends(get_current_user)):
    return _to_public(current_user)
