"""Tests for event creation service and authorization."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.event import Event
from app.models.user import User
from app.services.events import create_event


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def admin(db_session):
    user = User(
        email="admin@example.com",
        password_hash="not-used-in-this-test",
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def regular_user(db_session):
    user = User(
        email="user@example.com",
        password_hash="not-used-in-this-test",
        role="user",
    )
    db_session.add(user)
    db_session.commit()
    return user


def valid_event_data():
    return {
        "name": "Python Conference",
        "event_code": "PYCONF-2027",
        "description": "A practical Python event",
        "venue": "City Convention Centre",
        "category": "Technology",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=30),
        "ticket_price": 499.0,
        "total_seats": 150,
    }


def test_admin_can_create_event_and_initializes_available_seats(db_session, admin):
    event = create_event(db_session, admin, **valid_event_data())

    assert event.id is not None
    assert event.event_code == "PYCONF-2027"
    assert event.total_seats == 150
    assert event.available_seats == 150
    assert db_session.query(Event).count() == 1


def test_regular_user_cannot_create_event(db_session, regular_user):
    with pytest.raises(PermissionError, match="admin"):
        create_event(db_session, regular_user, **valid_event_data())

    assert db_session.query(Event).count() == 0


def test_event_creation_rejects_duplicate_event_code(db_session, admin):
    data = valid_event_data()
    create_event(db_session, admin, **data)

    with pytest.raises(ValueError, match="event code"):
        create_event(db_session, admin, **data)

    assert db_session.query(Event).count() == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", " "),
        ("ticket_price", -10),
        ("total_seats", 0),
    ],
)
def test_invalid_event_is_not_persisted(db_session, admin, field, value):
    data = valid_event_data()
    data[field] = value

    with pytest.raises(ValueError):
        create_event(db_session, admin, **data)

    assert db_session.query(Event).count() == 0
