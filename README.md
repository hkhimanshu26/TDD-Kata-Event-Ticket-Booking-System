# Event Ticket Booking System

A full-stack event ticket booking application built using **FastAPI, React, SQLAlchemy, SQLite, and JWT authentication**. The project follows a test-driven development approach and provides user authentication, event management, ticket booking, booking history, and cancellation.

## Features

### Backend
- User registration and login.
- JWT-based authentication.
- Secure password hashing using scrypt.
- Role-based access control for admin operations.
- Create, update, and delete events (admin only).
- Browse and search upcoming events.
- Filter events by name, venue, category, and ticket price.
- Book tickets with ticket-count and availability validation.
- Prevent booking more tickets than available seats.
- Save booking price and booking details.
- View personal booking history.
- Cancel bookings before the event starts.
- Restore available seats after cancellation.
- Prevent duplicate and unauthorized cancellations.
- Persistent database using SQLite by default; PostgreSQL can be configured.

### Frontend
- Responsive React application.
- User registration and login.
- Event dashboard with event cards.
- Event search and category filtering.
- Ticket booking interface.
- Booking confirmation and estimated total.
- My Bookings section.
- Booking cancellation.
- API integration with the FastAPI backend.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, Vite |
| Styling | CSS, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Authentication | JWT (HS256) |
| Testing | pytest, pytest-cov |
| Code quality | Ruff |
| Version control | Git and GitHub |

## Project Structure

```text
TDD-Kata-Event-Ticket-Booking-System/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   └── pyproject.toml
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
├── prompts/
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.11 or newer
- Node.js and npm
- Git

## Backend Setup

Open PowerShell and navigate to the backend directory:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Edit `backend/.env` and configure the values:

```env
DATABASE_URL=sqlite:///./ticket_booking.db
JWT_SECRET_KEY=replace-with-a-long-random-secret
```

Use a strong secret for your own environment. Never commit the real `.env` file.

Start the backend:

```powershell
python -m uvicorn app.main:app --reload --env-file .env
```

Backend URLs:

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

The database tables are created when the application starts.

## Frontend Setup

Open a second PowerShell terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the frontend at:

http://localhost:5173/

Keep the backend running while using the frontend.

To create a production build:

```powershell
npm run build
```

## Admin Account Setup

Newly registered accounts receive the `user` role by default.

To promote an existing registered account to admin, run this command from the `backend` directory. Replace the example email with the registered account's email:

```powershell
python -c "from app.database import SessionLocal; from app.models.user import User; db=SessionLocal(); user=db.query(User).filter_by(email='admin@example.com').first(); user.role='admin' if user else None; db.commit(); db.close()"
```

Admin privileges are required for event creation, updating, and deletion.

## API Endpoints

Protected endpoints require a JWT bearer token:

```text
Authorization: Bearer <access_token>
```

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register an account |
| POST | `/api/auth/login` | Public | Log in and obtain a token |
| GET | `/api/events` | Public | List and search upcoming events |
| POST | `/api/events` | Admin | Create an event |
| PATCH | `/api/events/{event_id}` | Admin | Update an event |
| DELETE | `/api/events/{event_id}` | Admin | Delete an event |
| POST | `/api/bookings` | Authenticated user | Book tickets |
| GET | `/api/bookings` | Authenticated user | View own bookings |
| POST | `/api/bookings/{booking_id}/cancel` | Booking owner | Cancel a booking |

Event listing supports the implemented search and filter parameters. Consult Swagger UI for the exact request schemas and available query parameters.

## Testing

Run the backend tests from the `backend` directory:

```powershell
python -m pytest -v
```

The latest full-suite result recorded during development was:

**105 tests passed, 2 deprecation warnings.**

Run the tests again after setting up the project to verify your environment.

Ruff was also used for Python code-quality checks during development.

## Test-Driven Development

The backend was developed with a focus on testable business rules, including:

- Authentication and authorization.
- Event creation permissions.
- Ticket availability and booking validation.
- Prevention of invalid ticket quantities.
- Booking ownership.
- Cancellation rules.
- Seat restoration.
- Duplicate cancellation prevention.

## Screenshots

Add screenshots of the running application here before submission.

Suggested screenshots:
1. Event dashboard.
2. Login and registration.
3. Event booking interface.
4. My Bookings page.
5. Successful API response in Swagger UI.
6. Test execution showing the passing test suite.

Save screenshot files in a `screenshots/` directory and link them here.

## My AI Usage

ChatGPT was used as an AI-assisted development and learning tool during this project.

### How AI was used
- Understanding the assignment requirements and breaking them into manageable tasks.
- Learning and applying FastAPI, SQLAlchemy, JWT authentication, and React concepts.
- Discussing backend architecture and API implementation.
- Creating and reviewing code examples.
- Troubleshooting errors during local development.
- Understanding automated test failures and debugging issues.
- Building and improving the React frontend.
- Preparing project documentation and setup instructions.

### My contribution
I worked through the implementation steps, executed the commands locally, integrated the code into the repository, tested the API and frontend, investigated errors, and verified the application behavior.

AI-generated suggestions were reviewed and tested during development rather than treated as automatically correct.

### Reflection
This project helped me understand how a frontend communicates with a REST API, how JWT authentication protects endpoints, how database operations support booking workflows, and how automated tests help validate business rules.

AI assistance helped accelerate learning and debugging, while hands-on implementation and testing helped me understand the application.

## AI Conversation Records

The `prompts/` directory is intended to contain the original AI-assisted conversation records required for the assignment. Add the complete exported or saved conversation histories there. Do not replace original conversation records with summaries.

## Security Notes

- Keep `.env` out of version control.
- Use a strong JWT secret.
- Do not publish real passwords, tokens, or private credentials.
- Use HTTPS and production-grade database configuration before deploying publicly.

## Future Improvements

- Date-range filtering for event discovery.
- Dedicated admin interface for event management and seat additions.
- Additional booking and event-management API capabilities.
- Database migrations.
- Automated frontend tests.
- Production deployment and monitoring.

## Repository

GitHub: https://github.com/hkhimanshu26/TDD-Kata-Event-Ticket-Booking-System
