from datetime import date, datetime
from models.notification import create_notification


def parse_date(date_str: str) -> date:
    """Parse YYYY-MM-DD string into a date object."""
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def evaluate_deadline(task: dict, today: date | None = None) -> dict:
    """
    Evaluate a task's deadline proximity and return visual indicator metadata.
    Visual indicators:
      - green: Completed tasks
      - blue: Upcoming tasks (> 3 days remaining)
      - orange: Approaching deadlines (due today, tomorrow, or within 3 days)
      - red: Overdue tasks (past deadline and not completed)
    """
    if today is None:
        today = date.today()

    deadline_date = parse_date(task["deadline"])
    days_remaining = (deadline_date - today).days

    if task["status"] == "Completed":
        return {
            "days_remaining": days_remaining,
            "indicator": "green",
            "badge_class": "success",
            "deadline_status": "Completed",
            "is_overdue": False,
            "is_due_today": False,
            "is_due_tomorrow": False,
            "is_approaching": False,
        }

    if days_remaining < 0:
        overdue_days = abs(days_remaining)
        return {
            "days_remaining": days_remaining,
            "indicator": "red",
            "badge_class": "danger",
            "deadline_status": f"Overdue by {overdue_days} day{'s' if overdue_days != 1 else ''}",
            "is_overdue": True,
            "is_due_today": False,
            "is_due_tomorrow": False,
            "is_approaching": False,
        }

    if days_remaining == 0:
        return {
            "days_remaining": 0,
            "indicator": "orange",
            "badge_class": "warning",
            "deadline_status": "Due Today",
            "is_overdue": False,
            "is_due_today": True,
            "is_due_tomorrow": False,
            "is_approaching": True,
        }

    if days_remaining == 1:
        return {
            "days_remaining": 1,
            "indicator": "orange",
            "badge_class": "warning",
            "deadline_status": "Due Tomorrow",
            "is_overdue": False,
            "is_due_today": False,
            "is_due_tomorrow": True,
            "is_approaching": True,
        }

    if days_remaining <= 3:
        return {
            "days_remaining": days_remaining,
            "indicator": "orange",
            "badge_class": "warning",
            "deadline_status": f"Approaching ({days_remaining} days left)",
            "is_overdue": False,
            "is_due_today": False,
            "is_due_tomorrow": False,
            "is_approaching": True,
        }

    return {
        "days_remaining": days_remaining,
        "indicator": "blue",
        "badge_class": "primary",
        "deadline_status": f"Upcoming ({days_remaining} days left)",
        "is_overdue": False,
        "is_due_today": False,
        "is_due_tomorrow": False,
        "is_approaching": False,
    }


def enrich_tasks_with_deadlines(tasks: list[dict], today: date | None = None) -> list[dict]:
    """Attach deadline evaluation metadata to each task dictionary."""
    if today is None:
        today = date.today()
    enriched = []
    for task in tasks:
        item = dict(task)
        item.update(evaluate_deadline(item, today=today))
        enriched.append(item)
    return enriched


def get_deadline_summary(tasks: list[dict], today: date | None = None) -> dict:
    """Group enriched tasks by deadline urgency categories."""
    if today is None:
        today = date.today()
    enriched = enrich_tasks_with_deadlines(tasks, today=today)

    overdue = [t for t in enriched if t["is_overdue"]]
    due_today = [t for t in enriched if t["is_due_today"]]
    due_tomorrow = [t for t in enriched if t["is_due_tomorrow"]]
    approaching = [t for t in enriched if t["is_approaching"] and not t["is_due_today"] and not t["is_due_tomorrow"]]
    upcoming = [t for t in enriched if t["indicator"] == "blue"]
    completed = [t for t in enriched if t["indicator"] == "green"]

    return {
        "all_tasks": enriched,
        "overdue": overdue,
        "due_today": due_today,
        "due_tomorrow": due_tomorrow,
        "approaching": approaching,
        "upcoming": upcoming,
        "completed": completed,
    }


def sync_deadline_notifications(user_id: int, tasks: list[dict], today: date | None = None):
    """
    Generate in-app notifications for overdue, due-today, and due-tomorrow tasks.
    Uses dedup_key per task and date to avoid duplicate notifications.
    """
    if today is None:
        today = date.today()
    today_str = today.isoformat()

    for task in tasks:
        if task["status"] == "Completed":
            continue
        info = evaluate_deadline(task, today=today)
        task_id = task["task_id"]
        title = task["title"]

        if info["is_overdue"]:
            create_notification(
                user_id,
                f"Overdue task: '{title}' was due on {task['deadline']}.",
                "overdue",
                dedup_key=f"overdue:{task_id}:{today_str}",
            )
        elif info["is_due_today"]:
            create_notification(
                user_id,
                f"Due today: '{title}' must be completed today ({task['deadline']}).",
                "due_today",
                dedup_key=f"due_today:{task_id}:{today_str}",
            )
        elif info["is_due_tomorrow"]:
            create_notification(
                user_id,
                f"Upcoming deadline: '{title}' is due tomorrow ({task['deadline']}).",
                "upcoming",
                dedup_key=f"due_tomorrow:{task_id}:{today_str}",
            )
