"""HTTP integration tests for event endpoints."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.event import Event
from app.models.user import User
from app.services.auth import create_access_token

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
        test_client.state.testing_session = testing_session
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def accounts(client):
    db = client.state.testing_session()
    admin = User(email="admin@example.com", password_hash="unused", role="admin")
    user = User(email="user@example.com", password_hash="unused", role="user")
    db.add_all([admin, user])
    db.commit()
    db.refresh(admin)
    db.refresh(user)
    tokens = {
        "admin": create_access_token(admin.id, secret_key=TEST_SECRET),
        "user": create_access_token(user.id, secret_key=TEST_SECRET),
    }
    db.close()
    return tokens


def event_payload(**overrides):
    payload = {
        "name": "Python Conference",
        "event_code": "PYCONF-2027",
        "description": "A practical Python event.",
        "venue": "City Hall",
        "category": "Technology",
        "starts_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "ticket_price": 500,
        "total_seats": 120,
    }
    payload.update(overrides)
    return payload


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_create_event_endpoint(client, accounts):
    response = client.post(
        "/api/events",
        json=event_payload(),
        headers=auth(accounts["admin"]),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Python Conference"
    assert body["event_code"] == "PYCONF-2027"
    assert body["total_seats"] == 120
    assert body["available_seats"] == 120


def test_regular_user_cannot_create_event_endpoint(client, accounts):
    response = client.post(
        "/api/events",
        json=event_payload(),
        headers=auth(accounts["user"]),
    )

    assert response.status_code == 403


def test_event_creation_requires_authentication(client):
    response = client.post("/api/events", json=event_payload())

    assert response.status_code == 401


def test_public_event_list_endpoint_returns_upcoming_events(client, accounts):
    created = client.post(
        "/api/events",
        json=event_payload(),
        headers=auth(accounts["admin"]),
    )
    assert created.status_code == 201

    response = client.get("/api/events")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_code"] == "PYCONF-2027"


def test_public_event_list_endpoint_supports_search_and_filters(client, accounts):
    db = client.state.testing_session()
    db.add_all([
        Event(
            name="Python Conference", event_code="PYTHON", venue="City Hall",
            category="Technology",
            starts_at=datetime.now(timezone.utc) + timedelta(days=20),
            ticket_price=500, total_seats=100, available_seats=100,
        ),
        Event(
            name="Music Night", event_code="MUSIC", venue="Arena",
            category="Music",
            starts_at=datetime.now(timezone.utc) + timedelta(days=25),
            ticket_price=200, total_seats=100, available_seats=100,
        ),
    ])
    db.commit()
    db.close()

    response = client.get(
        "/api/events",
        params={"search": "python", "min_price": 400, "max_price": 600},
    )

    assert response.status_code == 200
    assert [event["event_code"] for event in response.json()] == ["PYTHON"]


def test_admin_can_update_event_endpoint(client, accounts):
    created = client.post(
        "/api/events", json=event_payload(), headers=auth(accounts["admin"])
    )
    event_id = created.json()["id"]

    response = client.patch(
        f"/api/events/{event_id}",
        json={"name": "Updated Python Conference", "ticket_price": 650},
        headers=auth(accounts["admin"]),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Python Conference"
    assert response.json()["ticket_price"] == 650
    assert response.json()["available_seats"] == 120


def test_admin_can_delete_event_endpoint(client, accounts):
    created = client.post(
        "/api/events", json=event_payload(), headers=auth(accounts["admin"])
    )
    event_id = created.json()["id"]

    response = client.delete(
        f"/api/events/{event_id}", headers=auth(accounts["admin"])
    )

    assert response.status_code == 204
    assert client.get("/api/events").json() == []
