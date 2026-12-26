"""Smoke tests: booking lifecycle Pending -> Assigned -> Completed.

Run with:  python -m pytest tests/   (or python tests/test_app.py)
Uses a temporary database so real data is never touched.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module


def make_client():
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    tmp.close()
    app_module.DATABASE = tmp.name
    app_module.init_db()
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def login(client, username, password):
    return client.post("/login", data={"username": username,
                                       "password": password},
                       follow_redirects=True)


def test_booking_lifecycle():
    client = make_client()
    # Home page lists services and search works.
    assert b"Plumbing" in client.get("/").data
    assert b"Home Cleaning" in client.get("/?q=clean").data
    # Customer logs in and books.
    login(client, "customer1", "customer123")
    client.post("/book", data={"service_id": 1, "address": "Hosur",
                               "preferred_date": "2026-12-28"})
    assert b"Pending" in client.get("/dashboard").data
    client.get("/logout")
    # Admin assigns worker1 (seeded user id 2).
    login(client, "admin", "admin123")
    client.post("/assign/1", data={"worker_id": 2})
    assert b"Assigned" in client.get("/dashboard").data
    client.get("/logout")
    # Worker completes the job.
    login(client, "worker1", "worker123")
    client.post("/complete/1")
    assert b"Completed" in client.get("/dashboard").data


def test_role_protection():
    client = make_client()
    login(client, "customer1", "customer123")
    # A customer must not assign workers (admin-only action).
    response = client.post("/assign/1", data={"worker_id": 2},
                           follow_redirects=True)
    assert b"do not have permission" in response.data


if __name__ == "__main__":
    test_booking_lifecycle()
    test_role_protection()
    print("All tests passed")
