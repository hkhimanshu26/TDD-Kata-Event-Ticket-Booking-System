"""Database services for booking, listing, and cancelling tickets."""
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.domain.booking_rules import (
    BookingRuleError,
    calculate_total,
    validate_booking,
)
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User


def book_tickets(db: Session, user: User, event_id: int, tickets: object) -> Booking:
    event = db.get(Event, event_id)
    if event is None:
        raise LookupError("Event not found.")

    try:
        validate_booking(tickets, event.available_seats, event.starts_at)
        total = calculate_total(event.ticket_price, tickets)
    except BookingRuleError as exc:
        raise ValueError(str(exc)) from exc

    # Conditional update prevents two concurrent requests selling the same seats.
    result = db.execute(
        update(Event)
        .where(Event.id == event_id, Event.available_seats >= tickets)
        .values(available_seats=Event.available_seats - tickets)
    )
    if result.rowcount != 1:
        db.rollback()
        raise ValueError("Not enough seats are available.")

    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        ticket_count=tickets,
        total_price=total,
        status="confirmed",
    )
    db.add(booking)
    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise
    return booking


def list_user_bookings(db: Session, user: User) -> list[Booking]:
    return (
        db.query(Booking)
        .filter(Booking.user_id == user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )


def cancel_booking(db: Session, user: User, booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise LookupError("Booking not found.")
    if booking.user_id != user.id:
        raise PermissionError("Users can only cancel their own bookings.")
    if booking.status == "cancelled":
        raise ValueError("Booking is already cancelled.")

    event = db.get(Event, booking.event_id)
    if event is None:
        raise LookupError("Event not found.")

    try:
        validate_booking(1, event.available_seats, event.starts_at)
    except BookingRuleError as exc:
        # A cancellation is only allowed before the event starts. Seat count
        # is checked separately because cancellation returns, rather than books, seats.
        if "already started" in str(exc):
            raise ValueError("Cannot cancel after the event has started.") from exc

    booking.status = "cancelled"
    event.available_seats += booking.ticket_count
    db.commit()
    db.refresh(booking)
    return booking
