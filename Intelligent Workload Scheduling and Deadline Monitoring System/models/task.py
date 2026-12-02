from datetime import date, datetime, timedelta
from models.db import get_db


def create_task(
    user_id: int,
    title: str,
    description: str,
    category: str,
    priority: str,
    start_date: str,
    deadline: str,
    estimated_duration: float,
    status: str = "Pending",
) -> int:
    """Insert a new task for the given user and return its task_id."""
    db = get_db()
    completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if status == "Completed" else None
    cursor = db.execute(
        """
        INSERT INTO Tasks (
            user_id, title, description, category, priority,
            start_date, deadline, estimated_duration, status, completed_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            title.strip(),
            description.strip(),
            category.strip() or "General",
            priority,
            start_date,
            deadline,
            float(estimated_duration),
            status,
            completed_at,
        ),
    )
    db.commit()
    return cursor.lastrowid


def get_tasks_by_user(
    user_id: int,
    search: str = "",
    priority_filter: str = "",
    status_filter: str = "",
    sort_by: str = "deadline_asc",
) -> list[dict]:
    """Fetch tasks belonging strictly to user_id with optional filtering and sorting."""
    db = get_db()
    query = "SELECT * FROM Tasks WHERE user_id = ?"
    params: list = [user_id]

    if search:
        query += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ?)"
        pattern = f"%{search.strip().lower()}%"
        params.extend([pattern, pattern, pattern])

    if priority_filter and priority_filter in ("High", "Medium", "Low"):
        query += " AND priority = ?"
        params.append(priority_filter)

    if status_filter and status_filter in ("Pending", "In Progress", "Completed"):
        query += " AND status = ?"
        params.append(status_filter)

    sort_clauses = {
        "deadline_asc": "deadline ASC, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC",
        "deadline_desc": "deadline DESC",
        "priority": "CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC, deadline ASC",
        "duration_desc": "estimated_duration DESC, deadline ASC",
        "newest": "created_at DESC",
    }
    order_by = sort_clauses.get(sort_by, sort_clauses["deadline_asc"])
    query += f" ORDER BY {order_by}"

    rows = db.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_task_by_id(task_id: int, user_id: int):
    """Fetch a single task ensuring it belongs to user_id."""
    db = get_db()
    row = db.execute(
        "SELECT * FROM Tasks WHERE task_id = ? AND user_id = ?",
        (task_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def update_task(
    task_id: int,
    user_id: int,
    title: str,
    description: str,
    category: str,
    priority: str,
    start_date: str,
    deadline: str,
    estimated_duration: float,
    status: str,
) -> bool:
    """Update an existing task owned by user_id."""
    existing = get_task_by_id(task_id, user_id)
    if not existing:
        return False

    completed_at = existing["completed_at"]
    if status == "Completed" and existing["status"] != "Completed":
        completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    elif status != "Completed":
        completed_at = None

    db = get_db()
    db.execute(
        """
        UPDATE Tasks
        SET title = ?, description = ?, category = ?, priority = ?,
            start_date = ?, deadline = ?, estimated_duration = ?, status = ?, completed_at = ?
        WHERE task_id = ? AND user_id = ?
        """,
        (
            title.strip(),
            description.strip(),
            category.strip() or "General",
            priority,
            start_date,
            deadline,
            float(estimated_duration),
            status,
            completed_at,
            task_id,
            user_id,
        ),
    )
    db.commit()
    return True


def update_task_status(task_id: int, user_id: int, status: str) -> bool:
    """Update only the status of a task owned by user_id."""
    if status not in ("Pending", "In Progress", "Completed"):
        return False
    existing = get_task_by_id(task_id, user_id)
    if not existing:
        return False

    completed_at = (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if status == "Completed"
        else None
    )
    db = get_db()
    db.execute(
        "UPDATE Tasks SET status = ?, completed_at = ? WHERE task_id = ? AND user_id = ?",
        (status, completed_at, task_id, user_id),
    )
    db.commit()
    return True


def delete_task(task_id: int, user_id: int) -> bool:
    """Delete a task owned by user_id."""
    db = get_db()
    cursor = db.execute(
        "DELETE FROM Tasks WHERE task_id = ? AND user_id = ?",
        (task_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0


def seed_demo_tasks(user_id: int) -> int:
    """Insert optional sample tasks relative to today's date for quick demonstration."""
    today = date.today()
    samples = [
        (
            "Java Assignment",
            "Implement multithreaded socket server and unit tests for CS302.",
            "Academic",
            "High",
            today.isoformat(),
            (today + timedelta(days=1)).isoformat(),
            2.0,
            "Pending",
        ),
        (
            "Seminar Preparation",
            "Prepare slides and speaker notes on Distributed Consensus algorithms.",
            "Academic",
            "High",
            today.isoformat(),
            (today + timedelta(days=2)).isoformat(),
            3.0,
            "In Progress",
        ),
        (
            "Project Report",
            "Draft architecture, methodology, and evaluation sections.",
            "Work",
            "Medium",
            today.isoformat(),
            (today + timedelta(days=3)).isoformat(),
            4.0,
            "Pending",
        ),
        (
            "Weekly Team Sync Notes",
            "Summarize sprint action items and share with stakeholders.",
            "Work",
            "Low",
            today.isoformat(),
            today.isoformat(),
            1.0,
            "Pending",
        ),
        (
            "Database Schema Review",
            "Finalize ER diagram and normalization checks.",
            "Academic",
            "Medium",
            (today - timedelta(days=2)).isoformat(),
            (today - timedelta(days=1)).isoformat(),
            1.5,
            "Completed",
        ),
    ]
    for item in samples:
        create_task(user_id, *item)
    return len(samples)
