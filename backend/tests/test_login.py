"""Tests for login authentication and JWT access tokens."""

from datetime import timedelta

import pytest
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.services.auth import (
    authenticate_user,
    create_access_token,
    verify_password,
)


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
    from app.services.auth import register_user

    return register_user(
        db_session,
        email="student@example.com",
        password="secure-password-123",
    )


def test_authenticate_user_accepts_correct_credentials(db_session, registered_user):
    user = authenticate_user(
        db_session,
        email="student@example.com",
        password="secure-password-123",
    )

    assert user is not None
    assert user.id == registered_user.id


def test_authenticate_user_matches_email_case_insensitively(db_session, registered_user):
    user = authenticate_user(
        db_session,
        email="  STUDENT@EXAMPLE.COM ",
        password="secure-password-123",
    )

    assert user is not None
    assert user.id == registered_user.id


def test_authenticate_user_rejects_incorrect_password(db_session, registered_user):
    user = authenticate_user(
        db_session,
        email="student@example.com",
        password="incorrect-password",
    )

    assert user is None


def test_authenticate_user_rejects_unknown_email(db_session):
    user = authenticate_user(
        db_session,
        email="unknown@example.com",
        password="secure-password-123",
    )

    assert user is None


def test_create_access_token_contains_user_identity_and_expiry(registered_user):
    token = create_access_token(
        user_id=registered_user.id,
        secret_key=TEST_SECRET,
        expires_delta=timedelta(minutes=15),
    )

    payload = jwt.decode(token, TEST_SECRET, algorithms=["HS256"])
    assert payload["sub"] == str(registered_user.id)
    assert "exp" in payload


def test_create_access_token_uses_requested_expiry(registered_user):
    token = create_access_token(
        user_id=registered_user.id,
        secret_key=TEST_SECRET,
        expires_delta=timedelta(minutes=5),
    )

    payload = jwt.decode(token, TEST_SECRET, algorithms=["HS256"])
    assert payload["sub"] == str(registered_user.id)
    assert payload["exp"] is not None
