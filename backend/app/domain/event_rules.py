"""Pure validation rules for event creation.

These rules are independent of HTTP and database concerns so they can be
reused by services and API endpoints.
"""
from datetime import datetime, timezone
from math import isfinite
from numbers import Real


class EventRuleError(ValueError):
    """Raised when event details violate a business rule."""


def validate_event(
    *,
    name: object,
    event_code: object,
    venue: object,
    category: object,
    starts_at: object,
    ticket_price: object,
    total_seats: object,
    now: datetime | None = None,
) -> None:
    """Validate the required details for creating an event."""
    required_text = {
        "name": name,
        "event_code": event_code,
        "venue": venue,
        "category": category,
    }
    for field, value in required_text.items():
        if not isinstance(value, str) or not value.strip():
            raise EventRuleError(f"Event {field} must be non-empty text.")

    if not isinstance(starts_at, datetime):
        raise EventRuleError("Event start time must be a valid datetime in the future.")

    current_time = now or datetime.now(timezone.utc)
    event_time = starts_at
    if event_time.tzinfo is None:
        event_time = event_time.replace(tzinfo=timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)
    if event_time <= current_time:
        raise EventRuleError("Event start time must be in the future.")

    if (
        isinstance(ticket_price, bool)
        or not isinstance(ticket_price, Real)
        or not isfinite(float(ticket_price))
        or ticket_price < 0
    ):
        raise EventRuleError("Ticket price must be a finite, non-negative number.")

    if (
        isinstance(total_seats, bool)
        or not isinstance(total_seats, int)
        or total_seats <= 0
    ):
        raise EventRuleError("Total seats must be a positive whole number.")
