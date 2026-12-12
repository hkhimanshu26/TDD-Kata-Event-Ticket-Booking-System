"""HTTP integration tests for the authentication API.

These tests specify the public register and login endpoints before their
implementation is added.
"""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.user import User


TEST_SECRET = "test-only-secret-key-that-is-long-enough"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        session = testing_session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_register_endpoint_creates_account(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "  Student@Example.COM ",
            "password": "secure-password-123",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["email"] == "student@example.com"
    assert body["role"] == "user"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_endpoint_rejects_duplicate_email(client):
    payload = {
        "email": "student@example.com",
        "password": "secure-password-123",
    }
    first_response = client.post("/api/auth/register", json=payload)
    second_response = client.post(
        "/api/auth/register",
        json={**payload, "email": "STUDENT@example.com"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert "already registered" in second_response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "secure-password-123"},
        {"email": "student@example.com", "password": "short"},
    ],
)
def test_register_endpoint_rejects_invalid_input(client, payload):
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


def test_login_endpoint_returns_bearer_token(client):
    client.post(
        "/api/auth/register",
        json={
            "email": "student@example.com",
            "password": "secure-password-123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "STUDENT@example.com",
            "password": "secure-password-123",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)

    payload = jwt.decode(body["access_token"], TEST_SECRET, algorithms=["HS256"])
    assert payload["sub"] == "1"
    assert payload["exp"] > int(datetime.now(timezone.utc).timestamp())


def test_login_endpoint_rejects_incorrect_password(client):
    client.post(
        "/api/auth/register",
        json={
            "email": "student@example.com",
            "password": "secure-password-123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "student@example.com",
            "password": "incorrect-password",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
