# LEARNING.md — Study notes for Vaishu

## The story in one line
"Customers book home services, an admin assigns a worker, and the worker
marks the job completed — with login and role-based access for Customer,
Worker and Admin."

## How a request flows (most important idea)
Browser → Flask route (`@app.route`) → check login/role → SQL query on
SQLite → render HTML template with data → browser shows page.

Example: customer clicks Book → `POST /book` → `role_required("Customer")`
checks role → `INSERT INTO bookings ...` → redirect to dashboard.

## Key concepts, in simple words

1. **Route** — a URL connected to a Python function. `/login` runs `login()`.
2. **Session** — server remembers who logged in. We store only `user_id`
   in the session cookie; logout clears it.
3. **Password hashing** — we never store the real password.
   `generate_password_hash()` converts it to a one-way scrambled value;
   login compares with `check_password_hash()`.
4. **RBAC (role-based access control)** — the `role_required` decorator
   wraps a page so only allowed roles can open it. A customer opening an
   admin action gets "You do not have permission".
5. **Decorator** — `@login_required` above a function means "run the check
   first, then the function". Like a security guard at the door.
6. **SQLite + SQL** — tables: `users`, `services`, `bookings`.
   `bookings.customer_id` and `worker_id` point to `users.id` (foreign
   keys). `JOIN` combines tables to show names instead of numbers.
7. **Booking lifecycle** — status column moves Pending → Assigned →
   Completed. Each step is done by a different role. This is the heart of
   the project; explain it with the demo flow in README.
8. **Ownership check** — worker completes a booking only
   `WHERE id = ? AND worker_id = ?`, so nobody completes another's job.
9. **Templates (Jinja)** — HTML with `{{ variable }}` placeholders.
   `base.html` holds the common navbar; other pages `extend` it.

## Database tables

```
users(id, username, password_hash, role)
services(id, name, description, base_price)
bookings(id, customer_id, worker_id, service_id, address,
         preferred_date, status, created_at)
```

## Practice checklist
- [ ] Run the app and complete the demo flow for all 3 roles
- [ ] Explain session + hashing in your own words
- [ ] Add a new service in `SERVICES` list and see it appear
- [ ] Change a flash message text and find it in the browser
- [ ] Explain why admin cannot self-register
- [ ] Run `python tests/test_app.py` and read what each assert checks

## Interview questions this project prepares you for
1. How does login work in your project? → session + hashed password check.
2. How do you stop customers seeing admin pages? → role_required decorator.
3. Explain your database design. → 3 tables, foreign keys, JOINs.
4. One security practice you followed? → hashing, ownership check,
   secret key from environment variable.
