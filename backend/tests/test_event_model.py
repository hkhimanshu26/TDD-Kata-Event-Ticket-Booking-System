"""Database model tests for event records."""

from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.event import Event


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine, Session(engine)


def test_event_model_persists_event_details_and_inventory():
    engine, session = make_session()
    try:
        event = Event(
            name="Python Conference",
            event_code="PYCONF-2027",
            description="A practical Python event",
            venue="City Convention Centre",
            category="Technology",
            starts_at=datetime(2027, 1, 11, 10, 0, tzinfo=timezone.utc),
            ticket_price=499.00,
            total_seats=150,
            available_seats=150,
        )
        session.add(event)
        session.commit()
        session.refresh(event)

        saved = session.query(Event).filter_by(event_code="PYCONF-2027").one()
        assert saved.id == event.id
        assert saved.name == "Python Conference"
        assert saved.description == "A practical Python event"
        assert saved.venue == "City Convention Centre"
        assert saved.category == "Technology"
        assert saved.ticket_price == 499.00
        assert saved.total_seats == 150
        assert saved.available_seats == 150
        assert saved.starts_at.replace(tzinfo=timezone.utc) == datetime(
            2027, 1, 11, 10, 0, tzinfo=timezone.utc
        )
        assert saved.created_at is not None
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_event_code_must_be_unique():
    engine, session = make_session()
    try:
        event_details = {
            "name": "Python Conference",
            "event_code": "PYCONF-2027",
            "venue": "City Convention Centre",
            "category": "Technology",
            "starts_at": datetime(2027, 1, 11, 10, 0, tzinfo=timezone.utc),
            "ticket_price": 499.00,
            "total_seats": 150,
            "available_seats": 150,
        }
        session.add(Event(**event_details))
        session.commit()

        from sqlalchemy.exc import IntegrityError

        session.add(Event(**event_details))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("Duplicate event code should violate the unique constraint.")
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
