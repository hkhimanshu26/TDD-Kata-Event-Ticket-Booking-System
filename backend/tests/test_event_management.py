"""Tests for event discovery, filtering, updates, and deletion."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.event import Event
from app.models.user import User
from app.services.events import delete_event, list_events, update_event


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
    user = User(email="admin@example.com", password_hash="unused", role="admin")
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def regular_user(db_session):
    user = User(email="user@example.com", password_hash="unused", role="user")
    db_session.add(user)
    db_session.commit()
    return user


def add_event(db, *, name, code, venue, category, days, price):
    event = Event(
        name=name,
        event_code=code,
        venue=venue,
        category=category,
        starts_at=datetime.now(timezone.utc) + timedelta(days=days),
        ticket_price=price,
        total_seats=100,
        available_seats=100,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_list_events_returns_only_upcoming_events_in_date_order(db_session):
    later = add_event(
        db_session, name="Later Tech", code="LATER", venue="Hall B",
        category="Technology", days=20, price=500,
    )
    earlier = add_event(
        db_session, name="Earlier Music", code="EARLIER", venue="Hall A",
        category="Music", days=5, price=200,
    )
    add_event(
        db_session, name="Past Event", code="PAST", venue="Hall C",
        category="Technology", days=-2, price=100,
    )

    results = list_events(db_session)

    assert [event.id for event in results] == [earlier.id, later.id]


def test_list_events_filters_by_name_venue_and_category(db_session):
    matching = add_event(
        db_session, name="Python Summit", code="PYTHON", venue="City Hall",
        category="Technology", days=10, price=400,
    )
    add_event(
        db_session, name="Music Night", code="MUSIC", venue="City Hall",
        category="Music", days=12, price=300,
    )
    add_event(
        db_session, name="Python Workshop", code="WORKSHOP", venue="College",
        category="Technology", days=15, price=100,
    )

    assert [e.id for e in list_events(db_session, search="python")] == [
        matching.id,
        db_session.query(Event).filter_by(event_code="WORKSHOP").one().id,
    ]
    assert len(list_events(db_session, venue="city hall")) == 2
    assert len(list_events(db_session, category="technology")) == 2


def test_list_events_filters_by_price_range(db_session):
    add_event(
        db_session, name="Budget", code="BUDGET", venue="Hall",
        category="Tech", days=5, price=100,
    )
    premium = add_event(
        db_session, name="Premium", code="PREMIUM", venue="Hall",
        category="Tech", days=8, price=800,
    )

    results = list_events(db_session, min_price=500, max_price=1000)

    assert [event.id for event in results] == [premium.id]


def test_admin_can_update_event_details_without_changing_inventory(db_session, admin):
    event = add_event(
        db_session, name="Old Name", code="UPDATE", venue="Old Venue",
        category="Tech", days=10, price=100,
    )
    event.available_seats = 70
    db_session.commit()

    updated = update_event(
        db_session,
        admin,
        event.id,
        name="New Name",
        ticket_price=250,
    )

    assert updated.name == "New Name"
    assert updated.ticket_price == 250
    assert updated.available_seats == 70
    assert updated.total_seats == 100


def test_regular_user_cannot_update_event(db_session, regular_user):
    event = add_event(
        db_session, name="Event", code="NOUPDATE", venue="Hall",
        category="Tech", days=10, price=100,
    )

    with pytest.raises(PermissionError, match="admin"):
        update_event(db_session, regular_user, event.id, name="Changed")

    assert db_session.query(Event).one().name == "Event"


def test_admin_can_delete_event(db_session, admin):
    event = add_event(
        db_session, name="Remove Me", code="DELETE", venue="Hall",
        category="Tech", days=10, price=100,
    )

    delete_event(db_session, admin, event.id)

    assert db_session.query(Event).count() == 0


def test_regular_user_cannot_delete_event(db_session, regular_user):
    event = add_event(
        db_session, name="Keep Me", code="NODELETE", venue="Hall",
        category="Tech", days=10, price=100,
    )

    with pytest.raises(PermissionError, match="admin"):
        delete_event(db_session, regular_user, event.id)

    assert db_session.query(Event).count() == 1
