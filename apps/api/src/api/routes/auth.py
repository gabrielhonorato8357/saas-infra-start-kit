"""Authentication routes — register, login, me."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from api.errors import APIError
from api.middleware.auth import get_auth_context
from models.user import User
from services.auth_service import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class UserRegister(BaseModel):
    """Register request."""

    email: str
    password: str = Field(min_length=8)
    name: str | None = None


class UserLogin(BaseModel):
    """Login request."""

    email: str
    password: str


class UserResponse(BaseModel):
    """Authenticated user response."""

    id: str
    email: str
    name: str | None


class TokenResponse(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"
    expires_at: int
    user: UserResponse


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(body: UserRegister):
    """Register a user account."""
    email = _normalize_email(body.email)
    existing = await User.find_one(User.email == email)
    if existing:
        raise APIError(status_code=409, code="conflict", message="Email already registered")

    user = User(
        email=email,
        name=body.name,
        password_hash=hash_password(body.password),
    )
    await user.insert()
    return _user_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(body: UserLogin):
    """Exchange email/password for a JWT."""
    email = _normalize_email(body.email)
    user = await User.find_one(User.email == email)
    if not user or not verify_password(body.password, user.password_hash):
        raise APIError(status_code=401, code="unauthorized", message="Invalid credentials")
    if not user.is_active:
        raise APIError(status_code=403, code="forbidden", message="User is inactive")

    token, expires_at = create_access_token(subject=user.id, claims={"email": user.email})
    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        user=_user_response(user),
    )


@router.get("/me", response_model=UserResponse)
async def me(context: dict = Depends(get_auth_context)):
    """Return the current JWT-authenticated user."""
    user = context.get("user")
    if not isinstance(user, User):
        raise APIError(status_code=401, code="unauthorized", message="JWT required")
    return _user_response(user)


def _normalize_email(email: str) -> str:
    """Normalize email for lookup."""
    return email.strip().lower()


def _user_response(user: User) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, name=user.name)
