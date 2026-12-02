import sqlite3
from flask import current_app, g


def get_db():
    """Return a per-request SQLite connection with Row factory enabled."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        g.db = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db


def close_db(e=None):
    """Close the per-request database connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Initialize SQLite tables if they do not exist."""
    db_path = app.config["DATABASE_PATH"]
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS Tasks (
            task_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            category TEXT DEFAULT 'General',
            priority TEXT NOT NULL CHECK (priority IN ('High', 'Medium', 'Low')),
            start_date TEXT NOT NULL,
            deadline TEXT NOT NULL,
            estimated_duration REAL NOT NULL CHECK (estimated_duration > 0),
            status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'In Progress', 'Completed')),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            completed_at TEXT DEFAULT NULL,
            FOREIGN KEY (user_id) REFERENCES Users (user_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            notification_type TEXT NOT NULL,
            dedup_key TEXT DEFAULT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            is_read INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES Users (user_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS User_Settings (
            setting_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            work_start_time TEXT NOT NULL DEFAULT '09:00',
            work_end_time TEXT NOT NULL DEFAULT '17:00',
            available_hours REAL NOT NULL DEFAULT 8.0 CHECK (available_hours > 0 AND available_hours <= 24),
            scheduling_preference TEXT NOT NULL DEFAULT 'balanced',
            FOREIGN KEY (user_id) REFERENCES Users (user_id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON Tasks (user_id);
        CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON Tasks (deadline);
        CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON Notifications (user_id);
        CREATE INDEX IF NOT EXISTS idx_notifications_dedup ON Notifications (user_id, dedup_key);
        """
    )

    conn.commit()
    conn.close()
