"""Tests for JWT-protected user dependency."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.user import User
from app.services.auth import create_access_token, register_user

TEST_SECRET = "test-only-secret-key-that-is-long-enough"


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def registered_user(db_session):
    return register_user(
        db_session,
        email="student@example.com",
        password="secure-password-123",
    )


def test_current_user_returns_user_for_valid_token(db_session, registered_user, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    token = create_access_token(registered_user.id)

    from app.api.dependencies import get_current_user

    result = get_current_user(token, db_session)

    assert result.id == registered_user.id
    assert result.email == "student@example.com"


def test_current_user_rejects_token_with_invalid_signature(db_session, registered_user, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    token = create_access_token(registered_user.id, secret_key="different-signing-secret")

    from app.api.dependencies import get_current_user

    with pytest.raises(HTTPException) as error:
        get_current_user(token, db_session)

    assert error.value.status_code == 401


def test_current_user_rejects_expired_token(db_session, registered_user, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    expired_payload = {
        "sub": str(registered_user.id),
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    token = jwt.encode(expired_payload, TEST_SECRET, algorithm="HS256")

    from app.api.dependencies import get_current_user

    with pytest.raises(HTTPException) as error:
        get_current_user(token, db_session)

    assert error.value.status_code == 401


def test_current_user_rejects_token_for_unknown_user(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    token = create_access_token(user_id=99999)

    from app.api.dependencies import get_current_user

    with pytest.raises(HTTPException) as error:
        get_current_user(token, db_session)

    assert error.value.status_code == 401
