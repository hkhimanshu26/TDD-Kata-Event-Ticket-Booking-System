"""Event discovery and admin event-management endpoints."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database import get_db
from app.models.event import Event
from app.models.user import User
from app.services.events import create_event, delete_event, list_events, update_event

router = APIRouter(prefix="/api/events", tags=["events"])


class EventCreate(BaseModel):
    name: str
    event_code: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: float = Field(ge=0)
    total_seats: int = Field(gt=0)
    description: str | None = None


class EventUpdate(BaseModel):
    name: str | None = None
    event_code: str | None = None
    venue: str | None = None
    category: str | None = None
    starts_at: datetime | None = None
    ticket_price: float | None = Field(default=None, ge=0)
    total_seats: int | None = Field(default=None, gt=0)
    description: str | None = None


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    event_code: str
    description: str | None
    venue: str
    category: str
    starts_at: datetime
    ticket_price: float
    total_seats: int
    available_seats: int


def serialize(event: Event) -> EventResponse:
    return EventResponse.model_validate(event)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event_endpoint(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        event = create_event(db, current_user, **payload.model_dump())
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return serialize(event)


@router.get("", response_model=list[EventResponse])
def get_events(
    search: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="min_price cannot exceed max_price.")
    return [serialize(event) for event in list_events(
        db, search=search, venue=venue, category=category,
        min_price=min_price, max_price=max_price,
    )]


@router.patch("/{event_id}", response_model=EventResponse)
def patch_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        event = update_event(
            db, current_user, event_id, **payload.model_dump(exclude_unset=True)
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return serialize(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        delete_event(db, current_user, event_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
