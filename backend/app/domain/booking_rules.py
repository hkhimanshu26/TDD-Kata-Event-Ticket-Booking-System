"""Pure domain rules for event ticket booking.

Keeping these rules independent of HTTP and database code makes them easy
to test and reuse from API endpoints and services.
"""
from datetime import datetime, timezone
from math import isfinite
from numbers import Real


class BookingRuleError(ValueError):
    """Raised when a booking violates a business rule."""


def validate_booking(
    tickets: object,
    seats_available: int,
    event_starts_at: datetime,
    *,
    now: datetime | None = None,
) -> None:
    """Validate ticket quantity, inventory, and event start time."""
    if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
        raise BookingRuleError("Tickets must be a whole number of at least 1.")

    if isinstance(seats_available, bool) or not isinstance(seats_available, int) or seats_available < 0:
        raise BookingRuleError("Available seats must be a non-negative whole number.")

    if tickets > seats_available:
        raise BookingRuleError("Not enough seats are available.")

    if not isinstance(event_starts_at, datetime):
        raise BookingRuleError("Event start time must be a valid datetime.")

    current_time = now or datetime.now(timezone.utc)
    event_time = event_starts_at

    # Treat naive datetimes consistently as UTC; API inputs should ideally
    # include an explicit timezone offset.
    if event_time.tzinfo is None:
        event_time = event_time.replace(tzinfo=timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)

    if event_time <= current_time:
        raise BookingRuleError("This event has already started.")


def calculate_total(ticket_price: object, tickets: object) -> float:
    """Calculate the amount due using the price captured at booking time."""
    if isinstance(ticket_price, bool) or not isinstance(ticket_price, Real):
        raise BookingRuleError("Ticket price must be a valid non-negative number.")
    if not isfinite(float(ticket_price)) or ticket_price < 0:
        raise BookingRuleError("Ticket price must be a valid non-negative number.")
    if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
        raise BookingRuleError("Tickets must be a whole number of at least 1.")

    return round(float(ticket_price) * tickets, 2)
