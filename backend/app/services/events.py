"""Application services for event management."""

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
