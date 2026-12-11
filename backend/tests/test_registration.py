"""Integration tests for database-backed user registration.

The registration service, database layer, and User model are intentionally
not implemented yet. This file defines their expected behavior first.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.user import User
from app.services.auth import register_user, verify_password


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


def test_register_user_persists_normalized_email(db_session):
    user = register_user(
        db_session,
        email="  Student@Example.COM ",
        password="secure-password-123",
    )

    saved_user = db_session.query(User).filter_by(id=user.id).one()
    assert saved_user.email == "student@example.com"
    assert saved_user.id is not None


def test_register_user_stores_a_hash_not_the_plain_password(db_session):
    password = "secure-password-123"

    user = register_user(
        db_session,
        email="student@example.com",
        password=password,
    )

    assert user.password_hash != password
    assert verify_password(password, user.password_hash) is True


def test_register_user_rejects_duplicate_email_case_insensitively(db_session):
    register_user(
        db_session,
        email="student@example.com",
        password="secure-password-123",
    )

    with pytest.raises(ValueError, match="already registered"):
        register_user(
            db_session,
            email="STUDENT@example.com",
            password="another-password-456",
        )


@pytest.mark.parametrize("email", ["", "invalid-email", None])
def test_register_user_rejects_invalid_email_without_persisting(db_session, email):
    with pytest.raises(ValueError, match="valid email"):
        register_user(
            db_session,
            email=email,
            password="secure-password-123",
        )

    assert db_session.query(User).count() == 0


@pytest.mark.parametrize("password", ["short", "", None])
def test_register_user_rejects_invalid_password_without_persisting(db_session, password):
    with pytest.raises(ValueError, match="at least 8 characters"):
        register_user(
            db_session,
            email="student@example.com",
            password=password,
        )

    assert db_session.query(User).count() == 0
