# Smart Home Service Booking System

A web application for booking home services (plumbing, electrician,
cleaning, AC service and more), built by **Vaishnavi Devaraju** with
Python, Flask and SQLite.

## Features

- **Authentication** — register, login, logout; passwords stored hashed
  (Werkzeug), sessions managed by Flask.
- **Role-based access (RBAC)** — Customer, Worker and Admin each see only
  their own pages and actions, enforced by decorators.
- **Booking lifecycle** — `Pending → Assigned → Completed`:
  customer creates a booking, admin assigns a worker, worker completes it.
- **Admin dashboard** — total / pending / completed booking counts, user
  count, assign-worker controls.
- **Service search & filtering** — search services by name or keyword.

## Tech stack

Python · Flask · SQLite · Bootstrap 5 · HTML/CSS

## How to run

```bash
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 — the database and demo data are created
automatically on first run.

**Demo accounts (demo only — never use in production):**

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Admin |
| worker1 | worker123 | Worker |
| customer1 | customer123 | Customer |

Try the full flow: login as customer → book Plumbing → logout → login as
admin → assign worker1 → logout → login as worker1 → Mark completed.

## Tests

```bash
python tests/test_app.py
```

Verifies the full booking lifecycle and that customers cannot perform
admin-only actions. Uses a temporary database.

## Project structure

```
app.py            All routes, auth, role checks, booking logic
templates/        Bootstrap pages (index, login, register, dashboard, admin)
static/style.css  Small custom styling
tests/test_app.py Lifecycle + permission smoke tests
LEARNING.md       Step-by-step study notes to explain this project
```

## Security notes

Passwords are hashed, admin accounts cannot self-register, workers can only
complete bookings assigned to them, and the secret key is read from the
`SECRET_KEY` environment variable in production.
