"""Tests for ticket booking and cancellation services."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from app.services.bookings import book_tickets, cancel_booking, list_user_bookings


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def setup(db_session):
    user = User(email="booker@example.com", password_hash="unused")
    other = User(email="other@example.com", password_hash="unused")
    event = Event(
        name="Python Conference", event_code="PYBOOK", venue="Hall",
        category="Technology",
        starts_at=datetime.now(timezone.utc) + timedelta(days=5),
        ticket_price=250.0, total_seats=10, available_seats=10,
    )
    db_session.add_all([user, other, event])
    db_session.commit()
    return user, other, event


def test_booking_reduces_available_seats_and_snapshots_total(db_session, setup):
    user, _, event = setup
    booking = book_tickets(db_session, user, event.id, 3)
    assert booking.ticket_count == 3
    assert booking.total_price == 750.0
    assert booking.status == "confirmed"
    assert db_session.get(Event, event.id).available_seats == 7


def test_booking_rejects_insufficient_seats(db_session, setup):
    user, _, event = setup
    with pytest.raises(ValueError, match="Not enough seats"):
        book_tickets(db_session, user, event.id, 11)
    assert db_session.get(Event, event.id).available_seats == 10


def test_booking_rejects_missing_event(db_session, setup):
    user, _, _ = setup
    with pytest.raises(LookupError, match="Event not found"):
        book_tickets(db_session, user, 999, 1)


def test_cancellation_restores_seats_and_cannot_repeat(db_session, setup):
    user, _, event = setup
    booking = book_tickets(db_session, user, event.id, 2)
    cancel_booking(db_session, user, booking.id)
    assert db_session.get(Event, event.id).available_seats == 10
    assert db_session.get(Booking, booking.id).status == "cancelled"
    with pytest.raises(ValueError, match="already cancelled"):
        cancel_booking(db_session, user, booking.id)


def test_user_cannot_cancel_another_users_booking(db_session, setup):
    user, other, event = setup
    booking = book_tickets(db_session, user, event.id, 1)
    with pytest.raises(PermissionError, match="own"):
        cancel_booking(db_session, other, booking.id)


def test_users_only_see_their_own_bookings(db_session, setup):
    user, other, event = setup
    book_tickets(db_session, user, event.id, 1)
    book_tickets(db_session, other, event.id, 2)
    assert len(list_user_bookings(db_session, user)) == 1
