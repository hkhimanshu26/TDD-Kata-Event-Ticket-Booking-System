"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.bookings import router as bookings_router
from app.api.routes.events import router as events_router
from app.database import Base, engine

# Import models so SQLAlchemy registers every table before create_all runs.
from app.models.booking import Booking  # noqa: F401
from app.models.event import Event  # noqa: F401
from app.models.user import User  # noqa: F401


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Create missing database tables when the API starts."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Event Ticket Booking API",
    version="0.1.0",
    description="A test-driven REST API for booking event tickets.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Simple health endpoint for local and deployment checks."""
    return {"status": "ok"}
