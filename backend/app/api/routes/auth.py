"""Registration and login HTTP endpoints."""

import os

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth import authenticate_user, create_access_token, register_user


router = APIRouter(prefix="/api/auth", tags=["authentication"])


class RegisterRequest(BaseModel):
    """Fields required to create a user account."""

    model_config = ConfigDict(str_strip_whitespace=False)

    email: str
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    """Credentials required to obtain an access token."""

    email: str
    password: str


class UserResponse(BaseModel):
    """Public user details; never includes password data."""

    id: int
    email: str
    role: str


class LoginResponse(BaseModel):
    """Bearer access token returned after successful login."""

    access_token: str
    token_type: str = "bearer"


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new account and return its safe public fields."""
    try:
        user = register_user(db, request.email, request.password)
    except ValueError as exc:
        message = str(exc)
        response_status = (
            status.HTTP_409_CONFLICT
            if "already registered" in message.lower()
            else status.HTTP_422_UNPROCESSABLE_ENTITY
        )
        raise HTTPException(status_code=response_status, detail=message) from exc

    return UserResponse(id=user.id, email=user.email, role=user.role)


@router.post("/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Verify credentials and issue a signed JWT."""
    user = authenticate_user(db, request.email, request.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    secret_key = os.getenv("JWT_SECRET_KEY")
    if not secret_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET_KEY is not configured.",
        )

    token = create_access_token(user_id=user.id, secret_key=secret_key)
    return LoginResponse(access_token=token)
