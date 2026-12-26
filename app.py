"""
Smart Home Service Booking System — Flask + SQLite.

A small, readable web app. Three kinds of users (roles):
    Customer : registers, books a home service, tracks booking status
    Worker   : sees bookings assigned to them, marks them completed
    Admin    : sees everything, assigns workers, manages bookings

Booking lifecycle:  Pending -> Assigned -> Completed
                    (customer creates, admin assigns, worker completes)

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000

Demo accounts (created automatically on first run, DEMO ONLY):
    admin    / admin123     (Admin)
    worker1  / worker123    (Worker)
    customer1/ customer123  (Customer)
Never use demo passwords in a real deployment.
"""

import os
import sqlite3
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
# In production this must come from an environment variable, never hardcode.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.db")

SERVICES = [
    ("Plumbing", "Leak repair, tap and pipe fitting", 499),
    ("Electrician", "Wiring, switches, fan and light installation", 399),
    ("Home Cleaning", "Deep cleaning for rooms, kitchen and bathroom", 999),
    ("AC Service", "AC cleaning, gas refill and repair", 1499),
    ("Carpentry", "Furniture repair and custom woodwork", 599),
    ("Painting", "Interior wall painting per room", 2999),
]


# ----------------------------------------------------------------------
# Database helpers
# ----------------------------------------------------------------------
def get_db():
    """One database connection per request (Flask `g` object)."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # rows behave like dicts
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and seed services + demo users if they do not exist."""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('Customer','Worker','Admin'))
        );
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            base_price INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL REFERENCES users(id),
            worker_id INTEGER REFERENCES users(id),
            service_id INTEGER NOT NULL REFERENCES services(id),
            address TEXT NOT NULL,
            preferred_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending','Assigned','Completed')),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    for name, description, price in SERVICES:
        db.execute(
            "INSERT OR IGNORE INTO services (name, description, base_price) "
            "VALUES (?, ?, ?)",
            (name, description, price),
        )
    demo_users = [
        ("admin", "admin123", "Admin"),
        ("worker1", "worker123", "Worker"),
        ("customer1", "customer123", "Customer"),
    ]
    for username, password, role in demo_users:
        db.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role) "
            "VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role),
        )
    db.commit()
    db.close()


# ----------------------------------------------------------------------
# Login / role protection
# ----------------------------------------------------------------------
def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return get_db().execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def login_required(view):
    """Decorator: only logged-in users may open this page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    """Decorator: only the named roles may open this page (RBAC)."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if user is None:
                flash("Please log in first.")
                return redirect(url_for("login"))
            if user["role"] not in roles:
                flash("You do not have permission for that page.")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


# ----------------------------------------------------------------------
# Pages: home, register, login, logout
# ----------------------------------------------------------------------
@app.route("/")
def index():
    """Home page: list services, with optional search (?q=clean)."""
    query = request.args.get("q", "").strip()
    db = get_db()
    if query:
        services = db.execute(
            "SELECT * FROM services WHERE name LIKE ? OR description LIKE ?",
            (f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        services = db.execute("SELECT * FROM services").fetchall()
    return render_template("index.html", services=services, query=query,
                           user=current_user())


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        role = request.form["role"]
        # Admin accounts are never self-registered (security rule).
        if role not in ("Customer", "Worker"):
            flash("Please choose Customer or Worker.")
            return redirect(url_for("register"))
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash, role) "
                "VALUES (?, ?, ?)",
                (username, generate_password_hash(password), role),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("That username is already taken.")
            return redirect(url_for("register"))
        flash("Account created. Please log in.")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        # Passwords are stored hashed, never as plain text.
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Wrong username or password.")
            return redirect(url_for("login"))
        session.clear()
        session["user_id"] = user["id"]
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for("index"))


# ----------------------------------------------------------------------
# Dashboard: what each role sees
# ----------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    db = get_db()
    if user["role"] == "Customer":
        bookings = db.execute(
            """SELECT b.*, s.name AS service_name, w.username AS worker_name
               FROM bookings b
               JOIN services s ON s.id = b.service_id
               LEFT JOIN users w ON w.id = b.worker_id
               WHERE b.customer_id = ?
               ORDER BY b.id DESC""",
            (user["id"],),
        ).fetchall()
        services = db.execute("SELECT * FROM services").fetchall()
        return render_template("dashboard.html", user=user,
                               bookings=bookings, services=services)
    if user["role"] == "Worker":
        bookings = db.execute(
            """SELECT b.*, s.name AS service_name, c.username AS customer_name
               FROM bookings b
               JOIN services s ON s.id = b.service_id
               JOIN users c ON c.id = b.customer_id
               WHERE b.worker_id = ?
               ORDER BY b.id DESC""",
            (user["id"],),
        ).fetchall()
        return render_template("dashboard.html", user=user, bookings=bookings)
    # Admin sees all bookings plus counts for the dashboard cards.
    bookings = db.execute(
        """SELECT b.*, s.name AS service_name,
                  c.username AS customer_name, w.username AS worker_name
           FROM bookings b
           JOIN services s ON s.id = b.service_id
           JOIN users c ON c.id = b.customer_id
           LEFT JOIN users w ON w.id = b.worker_id
           ORDER BY b.id DESC"""
    ).fetchall()
    workers = db.execute(
        "SELECT * FROM users WHERE role = 'Worker'"
    ).fetchall()
    stats = {
        "total": db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "pending": db.execute(
            "SELECT COUNT(*) FROM bookings WHERE status='Pending'"
        ).fetchone()[0],
        "completed": db.execute(
            "SELECT COUNT(*) FROM bookings WHERE status='Completed'"
        ).fetchone()[0],
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
    }
    return render_template("admin.html", user=user, bookings=bookings,
                           workers=workers, stats=stats)


# ----------------------------------------------------------------------
# Booking actions
# ----------------------------------------------------------------------
@app.route("/book", methods=["POST"])
@role_required("Customer")
def book():
    """Customer creates a booking -> status starts as Pending."""
    user = current_user()
    db = get_db()
    db.execute(
        """INSERT INTO bookings
           (customer_id, service_id, address, preferred_date)
           VALUES (?, ?, ?, ?)""",
        (
            user["id"],
            request.form["service_id"],
            request.form["address"].strip(),
            request.form["preferred_date"],
        ),
    )
    db.commit()
    flash("Booking created. An admin will assign a worker soon.")
    return redirect(url_for("dashboard"))


@app.route("/assign/<int:booking_id>", methods=["POST"])
@role_required("Admin")
def assign(booking_id):
    """Admin assigns a worker -> status becomes Assigned."""
    db = get_db()
    db.execute(
        "UPDATE bookings SET worker_id = ?, status = 'Assigned' WHERE id = ?",
        (request.form["worker_id"], booking_id),
    )
    db.commit()
    flash("Worker assigned.")
    return redirect(url_for("dashboard"))


@app.route("/complete/<int:booking_id>", methods=["POST"])
@role_required("Worker")
def complete(booking_id):
    """Worker marks their own booking Completed (ownership checked)."""
    user = current_user()
    db = get_db()
    result = db.execute(
        """UPDATE bookings SET status = 'Completed'
           WHERE id = ? AND worker_id = ?""",
        (booking_id, user["id"]),
    )
    db.commit()
    if result.rowcount == 0:
        flash("That booking is not assigned to you.")
    else:
        flash("Booking marked completed. Thank you!")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
