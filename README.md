# Event Ticket Booking System

A test-driven REST API built with **FastAPI**, **SQLAlchemy**, and **JWT authentication**. The backend supports account registration/login, event discovery and administration, ticket booking, booking history, and cancellation.

## Current scope

This repository currently contains the backend API and automated tests. A React/frontend application is not included in this backend implementation.

## Features

- Register accounts and log in to receive a JWT bearer token.
- Store passwords as salted scrypt hashes.
- Restrict event creation, updates, and deletion to admin users.
- List upcoming events and filter by name, venue, category, and ticket price.
- Book tickets with ticket-count and available-seat validation.
- Prevent overselling through a conditional inventory update.
- Save the total price at booking time.
- View only the authenticated user's bookings.
- Cancel a booking before the event starts, restoring seats; prevent repeat or cross-user cancellation.
- SQLite by default; PostgreSQL supported through `DATABASE_URL`.

## Tech stack

- Python 3.11+
- FastAPI and Pydantic
- SQLAlchemy 2
- SQLite (default) / PostgreSQL
- JWT (HS256)
- pytest and pytest-cov

## Setup (Windows PowerShell)

Open PowerShell in the `backend` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Edit `.env` and set a long, random `JWT_SECRET_KEY`. For local development, keep the default SQLite URL:

```env
DATABASE_URL=sqlite:///./ticket_booking.db
JWT_SECRET_KEY=replace-with-a-long-random-secret
```

Start the API from the `backend` directory:

```powershell
uvicorn app.main:app --reload --env-file .env
```

The API creates missing database tables on startup. The local SQLite database file is created in the backend directory.

- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Make an admin account

New registrations receive the `user` role. Register the account normally, stop neither the API nor the database, and run this command from the `backend` directory after replacing the email:

```powershell
python -c "from app.database import SessionLocal; from app.models.user import User; db=SessionLocal(); user=db.query(User).filter_by(email='admin@example.com').first(); user.role='admin' if user else None; db.commit(); db.close()"
```

The command promotes the matching registered account. If the email is wrong or the account does not exist, register it first and run the command again.

## API endpoints

All protected endpoints require:

```
Authorization: Bearer <access_token>
```

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register a user |
| POST | `/api/auth/login` | Public | Obtain JWT token |
| GET | `/api/events` | Public | List/search upcoming events |
| POST | `/api/events` | Admin | Create event |
| PATCH | `/api/events/{event_id}` | Admin | Update event |
| DELETE | `/api/events/{event_id}` | Admin | Delete event |
| POST | `/api/bookings` | User | Book tickets |
| GET | `/api/bookings` | User | List own bookings |
| POST | `/api/bookings/{booking_id}/cancel` | Booking owner | Cancel own booking |

Use the interactive Swagger UI at `/docs` to explore request and response schemas.

## Run tests

From the `backend` directory:

```powershell
python -m pytest -v
```

Latest verified full-suite result during development: **105 passed, 2 deprecation warnings**. Re-run the command on your machine after pulling the latest commit to verify the current checkout.

## Environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy database connection; defaults to local SQLite |
| `JWT_SECRET_KEY` | Secret used to sign and verify access tokens; required for authentication |

Never commit the real `.env` file or production secrets.

## Notes

- Access tokens expire after 30 minutes by default.
- Admin role assignment is an operational step; public registration cannot choose the admin role.
- For production, configure PostgreSQL, a strong secret from the deployment environment, HTTPS, and a database migration strategy (for example, Alembic). The current startup table creation is suitable for this kata/development setup, not a replacement for production migrations.
