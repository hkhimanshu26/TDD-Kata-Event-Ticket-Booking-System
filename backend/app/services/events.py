"""Application services for event management."""

from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.event_rules import EventRuleError, validate_event
from app.models.event import Event
from app.models.user import User


def create_event(
    db: Session,
    current_user: User,
    *,
    name: object,
    event_code: object,
    venue: object,
    category: object,
    starts_at: object,
    ticket_price: object,
    total_seats: object,
    description: object = None,
) -> Event:
    """Create an event after enforcing admin access and domain validation."""
    if current_user is None or current_user.role != "admin":
        raise PermissionError("Only an admin can create events.")

    if description is not None and not isinstance(description, str):
        raise ValueError("Event description must be text.")

    try:
        validate_event(
            name=name,
            event_code=event_code,
            venue=venue,
            category=category,
            starts_at=starts_at,
            ticket_price=ticket_price,
            total_seats=total_seats,
        )
    except EventRuleError as exc:
        raise ValueError(str(exc)) from exc

    normalized_code = event_code.strip()
    existing = db.query(Event).filter_by(event_code=normalized_code).first()
    if existing is not None:
        raise ValueError("An event with this event code already exists.")

    event = Event(
        name=name.strip(),
        event_code=normalized_code,
        description=description.strip() if isinstance(description, str) else None,
        venue=venue.strip(),
        category=category.strip(),
        starts_at=starts_at,
        ticket_price=float(ticket_price),
        total_seats=total_seats,
        available_seats=total_seats,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("An event with this event code already exists.") from exc
    db.refresh(event)
    return event


def list_events(
    db: Session,
    *,
    search: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
) -> list[Event]:
    """Return upcoming events, optionally filtered by text and ticket price."""
    now = datetime.now(timezone.utc)
    query = db.query(Event).filter(Event.starts_at > now)

    if search and search.strip():
        query = query.filter(func.lower(Event.name).contains(search.strip().lower()))
    if venue and venue.strip():
        query = query.filter(func.lower(Event.venue).contains(venue.strip().lower()))
    if category and category.strip():
        query = query.filter(
            func.lower(Event.category).contains(category.strip().lower())
        )
    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)

    return query.order_by(Event.starts_at.asc()).all()


def update_event(
    db: Session,
    current_user: User,
    event_id: int,
    **changes: object,
) -> Event:
    """Update event details; only admins may do so."""
    if current_user is None or current_user.role != "admin":
        raise PermissionError("Only an admin can update events.")

    event = db.get(Event, event_id)
    if event is None:
        raise LookupError("Event not found.")

    allowed_fields = {
        "name", "event_code", "description", "venue", "category",
        "starts_at", "ticket_price", "total_seats",
    }
    unknown_fields = set(changes) - allowed_fields
    if unknown_fields:
        raise ValueError(f"Unsupported event field: {sorted(unknown_fields)[0]}.")
    if not changes:
        return event

    values = {
        "name": event.name,
        "event_code": event.event_code,
        "venue": event.venue,
        "category": event.category,
        "starts_at": event.starts_at,
        "ticket_price": event.ticket_price,
        "total_seats": event.total_seats,
    }
    values.update({key: value for key, value in changes.items() if key != "description"})
    try:
        validate_event(**values)
    except EventRuleError as exc:
        raise ValueError(str(exc)) from exc

    new_total = values["total_seats"]
    booked_seats = event.total_seats - event.available_seats
    if new_total < booked_seats:
        raise ValueError("Total seats cannot be less than seats already booked.")

    if "event_code" in changes:
        duplicate = (
            db.query(Event)
            .filter(Event.event_code == str(values["event_code"]).strip(), Event.id != event.id)
            .first()
        )
        if duplicate is not None:
            raise ValueError("An event with this event code already exists.")

    description = changes.get("description", event.description)
    if description is not None and not isinstance(description, str):
        raise ValueError("Event description must be text.")

    for field in ("name", "event_code", "venue", "category"):
        if field in changes:
            setattr(event, field, str(values[field]).strip())
    for field in ("starts_at", "ticket_price"):
        if field in changes:
            setattr(event, field, values[field] if field == "starts_at" else float(values[field]))
    if "total_seats" in changes:
        event.total_seats = new_total
        event.available_seats = new_total - booked_seats
    if "description" in changes:
        event.description = description.strip() if description is not None else None

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("An event with this event code already exists.") from exc
    db.refresh(event)
    return event


def delete_event(db: Session, current_user: User, event_id: int) -> None:
    """Delete an event; only admins may do so."""
    if current_user is None or current_user.role != "admin":
        raise PermissionError("Only an admin can delete events.")

    event = db.get(Event, event_id)
    if event is None:
        raise LookupError("Event not found.")

    db.delete(event)
    db.commit()
