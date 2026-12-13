"""FastAPI application entry point."""

from fastapi import FastAPI

from app.api.routes.auth import router as auth_router
from app.api.routes.bookings import router as bookings_router
from app.api.routes.events import router as events_router


app = FastAPI(
    title="Event Ticket Booking API",
    version="0.1.0",
    description="A test-driven REST API for booking event tickets.",
)

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Simple health endpoint for local and deployment checks."""
    return {"status": "ok"}
