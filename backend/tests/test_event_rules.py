"""Tests for event creation business rules.

These tests define valid event data and reject invalid values before the
event model or API is implemented.
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.event_rules import EventRuleError, validate_event


NOW = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)


def valid_event_data():
    return {
        "name": "Python Conference",
        "event_code": "PYCONF-2027",
        "venue": "City Convention Centre",
        "category": "Technology",
        "starts_at": NOW + timedelta(days=30),
        "ticket_price": 499.0,
        "total_seats": 150,
    }


def test_event_accepts_valid_details():
    validate_event(**valid_event_data(), now=NOW)


@pytest.mark.parametrize(
    "field",
    ["name", "event_code", "venue", "category"],
)
def test_event_rejects_missing_or_blank_required_text(field):
    data = valid_event_data()
    data[field] = "   "

    with pytest.raises(EventRuleError):
        validate_event(**data, now=NOW)


@pytest.mark.parametrize(
    "starts_at",
    [
        NOW - timedelta(seconds=1),
        NOW,
        "not-a-datetime",
        None,
    ],
)
def test_event_rejects_invalid_or_non_future_start_time(starts_at):
    data = valid_event_data()
    data["starts_at"] = starts_at

    with pytest.raises(EventRuleError, match="future"):
        validate_event(**data, now=NOW)


@pytest.mark.parametrize("ticket_price", [-1, float("inf"), float("nan"), "free", None])
def test_event_rejects_invalid_ticket_price(ticket_price):
    data = valid_event_data()
    data["ticket_price"] = ticket_price

    with pytest.raises(EventRuleError, match="price"):
        validate_event(**data, now=NOW)


@pytest.mark.parametrize("total_seats", [0, -1, 1.5, True, None, "100"])
def test_event_rejects_invalid_total_seat_count(total_seats):
    data = valid_event_data()
    data["total_seats"] = total_seats

    with pytest.raises(EventRuleError, match="seats"):
        validate_event(**data, now=NOW)


def test_event_rejects_non_text_required_fields():
    data = valid_event_data()
    data["name"] = 123

    with pytest.raises(EventRuleError, match="name"):
        validate_event(**data, now=NOW)
