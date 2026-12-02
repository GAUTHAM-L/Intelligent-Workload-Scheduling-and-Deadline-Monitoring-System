from werkzeug.security import check_password_hash, generate_password_hash
from models.db import get_db


def create_user(full_name: str, email: str, password: str) -> int:
    """Create a new user and initialize default User_Settings."""
    db = get_db()
    password_hash = generate_password_hash(password)
    cursor = db.execute(
        "INSERT INTO Users (full_name, email, password_hash) VALUES (?, ?, ?)",
        (full_name.strip(), email.strip().lower(), password_hash),
    )
    user_id = cursor.lastrowid
    db.execute(
        """
        INSERT INTO User_Settings (user_id, work_start_time, work_end_time, available_hours, scheduling_preference)
        VALUES (?, '09:00', '17:00', 8.0, 'balanced')
        """,
        (user_id,),
    )
    db.commit()
    return user_id


def get_user_by_email(email: str):
    """Fetch user row by email (case-insensitive)."""
    db = get_db()
    return db.execute(
        "SELECT * FROM Users WHERE LOWER(email) = LOWER(?)",
        (email.strip(),),
    ).fetchone()


def get_user_by_id(user_id: int):
    """Fetch user row by user_id."""
    db = get_db()
    return db.execute(
        "SELECT * FROM Users WHERE user_id = ?",
        (user_id,),
    ).fetchone()


def verify_password(user_row, password: str) -> bool:
    """Verify plaintext password against stored hash."""
    if not user_row:
        return False
    return check_password_hash(user_row["password_hash"], password)


def update_user_profile(user_id: int, full_name: str, email: str):
    """Update user's full name and email."""
    db = get_db()
    db.execute(
        "UPDATE Users SET full_name = ?, email = ? WHERE user_id = ?",
        (full_name.strip(), email.strip().lower(), user_id),
    )
    db.commit()


def update_user_password(user_id: int, new_password: str):
    """Update user's password hash."""
    db = get_db()
    password_hash = generate_password_hash(new_password)
    db.execute(
        "UPDATE Users SET password_hash = ? WHERE user_id = ?",
        (password_hash, user_id),
    )
    db.commit()


def get_user_settings(user_id: int) -> dict:
    """Fetch user's scheduling settings, creating defaults if missing."""
    db = get_db()
    row = db.execute(
        "SELECT * FROM User_Settings WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        db.execute(
            """
            INSERT INTO User_Settings (user_id, work_start_time, work_end_time, available_hours, scheduling_preference)
            VALUES (?, '09:00', '17:00', 8.0, 'balanced')
            """,
            (user_id,),
        )
        db.commit()
        row = db.execute(
            "SELECT * FROM User_Settings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row)


def update_user_settings(
    user_id: int,
    work_start_time: str,
    work_end_time: str,
    available_hours: float,
    scheduling_preference: str,
):
    """Update user's working hours and scheduling preferences."""
    db = get_db()
    db.execute(
        """
        UPDATE User_Settings
        SET work_start_time = ?, work_end_time = ?, available_hours = ?, scheduling_preference = ?
        WHERE user_id = ?
        """,
        (work_start_time, work_end_time, available_hours, scheduling_preference, user_id),
    )
    db.commit()
