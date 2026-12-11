"""Test-first specifications for event booking domain rules.

These tests intentionally precede the implementation. The first run should be
RED until app.domain.booking_rules is implemented.
"""
from datetime import datetime, timedelta, timezone

import pytest

from app.domain.booking_rules import (
    BookingRuleError,
    calculate_total,
    validate_booking,
)


def test_booking_accepts_a_positive_whole_ticket_count():
    validate_booking(tickets=2, seats_available=5, event_starts_at=datetime.now(timezone.utc) + timedelta(days=1))


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "2", None])
def test_booking_rejects_invalid_ticket_counts(tickets):
    with pytest.raises(BookingRuleError, match="whole number of at least 1"):
        validate_booking(tickets=tickets, seats_available=5, event_starts_at=datetime.now(timezone.utc) + timedelta(days=1))


def test_booking_rejects_more_tickets_than_available_seats():
    with pytest.raises(BookingRuleError, match="Not enough seats"):
        validate_booking(tickets=3, seats_available=2, event_starts_at=datetime.now(timezone.utc) + timedelta(days=1))


def test_booking_rejects_events_that_have_already_started():
    with pytest.raises(BookingRuleError, match="already started"):
        validate_booking(tickets=1, seats_available=5, event_starts_at=datetime.now(timezone.utc) - timedelta(seconds=1))


def test_total_uses_the_ticket_price_at_booking_time():
    assert calculate_total(ticket_price=125.50, tickets=3) == 376.50


@pytest.mark.parametrize("ticket_price,tickets", [(-1, 2), (10, 0), ("10", 2)])
def test_total_rejects_invalid_price_or_ticket_values(ticket_price, tickets):
    with pytest.raises(BookingRuleError):
        calculate_total(ticket_price=ticket_price, tickets=tickets)
