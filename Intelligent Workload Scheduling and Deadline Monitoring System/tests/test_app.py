import os
import tempfile
from datetime import date, timedelta

import pytest

from app import create_app
from services.deadline_monitor import evaluate_deadline
from services.scheduling import generate_daily_schedule
from services.workload_analyzer import analyze_workload


@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    app = create_app({"TESTING": True, "DATABASE_PATH": db_path, "SECRET_KEY": "test-secret"})

    with app.test_client() as test_client:
        yield test_client

    if os.path.exists(db_path):
        os.remove(db_path)


def register_and_login(client, name="Alice Student", email="alice@example.com", password="password123"):
    resp = client.post(
        "/register",
        data={
            "full_name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return resp


def test_auth_register_login_logout(client):
    # Mismatched passwords should fail
    resp = client.post(
        "/register",
        data={
            "full_name": "Bob",
            "email": "bob@example.com",
            "password": "password123",
            "confirm_password": "different",
        },
        follow_redirects=True,
    )
    assert b"Passwords do not match" in resp.data

    # Valid registration
    resp = register_and_login(client, "Bob User", "bob@example.com", "password123")
    assert b"Welcome, Bob User" in resp.data

    # Logout
    resp = client.get("/logout", follow_redirects=True)
    assert b"logged out securely" in resp.data

    # Protected route redirects to login
    resp = client.get("/dashboard", follow_redirects=True)
    assert b"Sign in to manage your tasks" in resp.data

    # Login
    resp = client.post(
        "/login",
        data={"email": "bob@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert b"Welcome back, Bob User" in resp.data


def test_task_crud_and_user_isolation(client):
    today = date.today()
    tomorrow = (today + timedelta(days=1)).isoformat()

    # User A registers and creates a task
    register_and_login(client, "User A", "a@example.com")
    resp = client.post(
        "/tasks/add",
        data={
            "title": "Java Assignment",
            "description": "Multithreading lab",
            "category": "Academic",
            "priority": "High",
            "start_date": today.isoformat(),
            "deadline": tomorrow,
            "estimated_duration": "2.0",
            "status": "Pending",
        },
        follow_redirects=True,
    )
    assert b"Java Assignment" in resp.data

    # Edit task
    resp = client.post(
        "/tasks/1/edit",
        data={
            "title": "Java Assignment Updated",
            "description": "Updated notes",
            "category": "Academic",
            "priority": "High",
            "start_date": today.isoformat(),
            "deadline": tomorrow,
            "estimated_duration": "2.5",
            "status": "In Progress",
        },
        follow_redirects=True,
    )
    assert b"Java Assignment Updated" in resp.data

    # Search & filter
    resp = client.get("/tasks?q=Updated&priority=High&status=In+Progress")
    assert b"Java Assignment Updated" in resp.data

    # User B registers and must NOT access User A's task
    client.get("/logout")
    register_and_login(client, "User B", "b@example.com")
    resp = client.get("/tasks")
    assert b"Java Assignment Updated" not in resp.data

    resp = client.get("/tasks/1/edit", follow_redirects=True)
    assert b"Task not found or access denied" in resp.data

    resp = client.post("/tasks/1/delete", follow_redirects=True)
    assert b"Task not found or access denied" in resp.data


def test_intelligent_scheduling_algorithm():
    today = date(2026, 12, 2)
    tasks = [
        {
            "task_id": 1,
            "title": "Java Assignment",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "start_date": "2026-12-02",
            "deadline": "2026-12-03",  # Tomorrow
            "estimated_duration": 2.0,
            "status": "Pending",
        },
        {
            "task_id": 2,
            "title": "Project Report",
            "description": "",
            "category": "Work",
            "priority": "Medium",
            "start_date": "2026-12-02",
            "deadline": "2026-12-05",  # 3 days
            "estimated_duration": 4.0,
            "status": "Pending",
        },
        {
            "task_id": 3,
            "title": "Seminar Preparation",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "start_date": "2026-12-02",
            "deadline": "2026-12-04",  # 2 days
            "estimated_duration": 3.0,
            "status": "Pending",
        },
        {
            "task_id": 4,
            "title": "Completed Reading",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "start_date": "2026-12-01",
            "deadline": "2026-12-02",
            "estimated_duration": 1.0,
            "status": "Completed",
        },
    ]
    settings = {
        "work_start_time": "09:00",
        "work_end_time": "17:00",
        "available_hours": 6.0,
        "scheduling_preference": "balanced",
    }

    result = generate_daily_schedule(tasks, settings, today=today)
    scheduled_titles = [t["title"] for t in result["scheduled_tasks"]]
    deferred_titles = [t["title"] for t in result["deferred_tasks"]]

    # Completed task must not appear
    assert "Completed Reading" not in scheduled_titles
    assert "Completed Reading" not in deferred_titles

    # Java Assignment (High, Tomorrow, 2h) then Seminar Preparation (High, 2 Days, 3h) = 5h <= 6h
    assert scheduled_titles == ["Java Assignment", "Seminar Preparation"]
    assert result["scheduled_tasks"][0]["start_time"] == "09:00 AM"
    assert result["scheduled_tasks"][0]["end_time"] == "11:00 AM"
    assert result["scheduled_tasks"][1]["start_time"] == "11:00 AM"
    assert result["scheduled_tasks"][1]["end_time"] == "02:00 PM"

    # Project Report (4h) does not fit in remaining 1h, so it must be deferred
    assert deferred_titles == ["Project Report"]
    assert result["total_scheduled_hours"] == 5.0
    assert result["overload_warning"] is not None


def test_deadline_monitoring_indicators():
    today = date(2026, 12, 2)
    assert evaluate_deadline({"deadline": "2026-12-01", "status": "Completed"}, today)["indicator"] == "green"
    assert evaluate_deadline({"deadline": "2026-12-01", "status": "Pending"}, today)["indicator"] == "red"
    assert evaluate_deadline({"deadline": "2026-12-02", "status": "Pending"}, today)["indicator"] == "orange"
    assert evaluate_deadline({"deadline": "2026-12-03", "status": "Pending"}, today)["indicator"] == "orange"
    assert evaluate_deadline({"deadline": "2026-12-10", "status": "Pending"}, today)["indicator"] == "blue"


def test_workload_analysis_and_pages(client):
    register_and_login(client, "Planner", "planner@example.com")

    # Seed demo tasks via route
    resp = client.post("/tasks/seed-demo", follow_redirects=True)
    assert b"Added 5 sample tasks" in resp.data

    # Check Dashboard, Smart Schedule, Calendar (month & week), Notifications, Workload, Settings
    for route in [
        "/dashboard",
        "/tasks",
        "/schedule",
        "/calendar?view=month",
        "/calendar?view=week",
        "/notifications",
        "/workload",
        "/settings",
        "/health",
    ]:
        r = client.get(route)
        assert r.status_code == 200, f"Route {route} failed with {r.status_code}"

    # Regenerate schedule
    resp = client.post("/schedule/regenerate", follow_redirects=True)
    assert b"Smart schedule regenerated" in resp.data

    # Update settings
    resp = client.post(
        "/settings",
        data={
            "form_type": "schedule",
            "work_start_time": "08:00",
            "work_end_time": "18:00",
            "available_hours": "10",
            "scheduling_preference": "urgent_first",
        },
        follow_redirects=True,
    )
    assert b"Working hours and scheduling preferences saved" in resp.data
