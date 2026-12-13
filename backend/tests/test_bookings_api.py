"""HTTP integration tests for authenticated ticket booking endpoints."""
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

SECRET = "booking-api-test-secret-key-long-enough"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", SECRET)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        test_client.db_factory = factory
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def setup(client):
    db = client.db_factory()
    user = User(email="api-user@example.com", password_hash="unused")
    other = User(email="api-other@example.com", password_hash="unused")
    event = Event(
        name="API Conference", event_code="API-BOOK", venue="Main Hall",
        category="Technology", starts_at=datetime.now(timezone.utc) + timedelta(days=10),
        ticket_price=300, total_seats=5, available_seats=5,
    )
    db.add_all([user, other, event])
    db.commit()
    db.refresh(user)
    db.refresh(other)
    db.refresh(event)
    result = {
        "user": create_access_token(user.id, secret_key=SECRET),
        "other": create_access_token(other.id, secret_key=SECRET),
        "event_id": event.id,
    }
    db.close()
    return result


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_booking_endpoint_requires_authentication(client, setup):
    response = client.post("/api/bookings", json={"event_id": setup["event_id"], "ticket_count": 1})
    assert response.status_code == 401


def test_user_can_book_tickets_and_view_own_booking(client, setup):
    response = client.post(
        "/api/bookings",
        json={"event_id": setup["event_id"], "ticket_count": 2},
        headers=headers(setup["user"]),
    )
    assert response.status_code == 201
    assert response.json()["total_price"] == 600
    assert response.json()["status"] == "confirmed"

    listed = client.get("/api/bookings", headers=headers(setup["user"]))
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert client.get("/api/bookings", headers=headers(setup["other"])).json() == []


def test_booking_endpoint_rejects_overbooking(client, setup):
    response = client.post(
        "/api/bookings",
        json={"event_id": setup["event_id"], "ticket_count": 6},
        headers=headers(setup["user"]),
    )
    assert response.status_code == 422


def test_user_can_cancel_booking_and_restore_inventory(client, setup):
    created = client.post(
        "/api/bookings",
        json={"event_id": setup["event_id"], "ticket_count": 2},
        headers=headers(setup["user"]),
    )
    booking_id = created.json()["id"]
    cancelled = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers(setup["user"]))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    db = client.db_factory()
    event = db.get(Event, setup["event_id"])
    assert event.available_seats == 5
    db.close()


def test_user_cannot_cancel_another_users_booking(client, setup):
    created = client.post(
        "/api/bookings",
        json={"event_id": setup["event_id"], "ticket_count": 1},
        headers=headers(setup["user"]),
    )
    response = client.post(
        f"/api/bookings/{created.json()['id']}/cancel",
        headers=headers(setup["other"]),
    )
    assert response.status_code == 403


def test_booking_cannot_be_cancelled_twice(client, setup):
    created = client.post(
        "/api/bookings",
        json={"event_id": setup["event_id"], "ticket_count": 1},
        headers=headers(setup["user"]),
    )
    url = f"/api/bookings/{created.json()['id']}/cancel"
    assert client.post(url, headers=headers(setup["user"])).status_code == 200
    assert client.post(url, headers=headers(setup["user"])).status_code == 422
