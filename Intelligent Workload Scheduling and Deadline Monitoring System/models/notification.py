from models.db import get_db


def create_notification(
    user_id: int,
    message: str,
    notification_type: str,
    dedup_key: str | None = None,
) -> bool:
    """
    Insert a notification for user_id.
    If dedup_key is provided and a notification with the same dedup_key already exists
    for this user, skip inserting to avoid duplicate notifications.
    Returns True if created, False if deduplicated.
    """
    db = get_db()
    if dedup_key:
        existing = db.execute(
            "SELECT notification_id FROM Notifications WHERE user_id = ? AND dedup_key = ?",
            (user_id, dedup_key),
        ).fetchone()
        if existing:
            return False

    db.execute(
        """
        INSERT INTO Notifications (user_id, message, notification_type, dedup_key)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, message, notification_type, dedup_key),
    )
    db.commit()
    return True


def get_notifications_by_user(user_id: int, limit: int = 50) -> list[dict]:
    """Fetch notifications for user_id ordered newest first."""
    db = get_db()
    rows = db.execute(
        """
        SELECT * FROM Notifications
        WHERE user_id = ?
        ORDER BY is_read ASC, created_at DESC, notification_id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def get_unread_count(user_id: int) -> int:
    """Return number of unread notifications for user_id."""
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS cnt FROM Notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
    ).fetchone()
    return int(row["cnt"]) if row else 0


def mark_notification_read(notification_id: int, user_id: int) -> bool:
    """Mark a single notification as read."""
    db = get_db()
    cursor = db.execute(
        "UPDATE Notifications SET is_read = 1 WHERE notification_id = ? AND user_id = ?",
        (notification_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0


def mark_all_notifications_read(user_id: int) -> int:
    """Mark all notifications for user_id as read."""
    db = get_db()
    cursor = db.execute(
        "UPDATE Notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
        (user_id,),
    )
    db.commit()
    return cursor.rowcount


def delete_notification(notification_id: int, user_id: int) -> bool:
    """Delete a notification belonging to user_id."""
    db = get_db()
    cursor = db.execute(
        "DELETE FROM Notifications WHERE notification_id = ? AND user_id = ?",
        (notification_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0
