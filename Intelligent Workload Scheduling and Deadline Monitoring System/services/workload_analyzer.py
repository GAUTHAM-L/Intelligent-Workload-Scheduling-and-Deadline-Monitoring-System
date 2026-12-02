from datetime import date, timedelta
from services.deadline_monitor import evaluate_deadline, parse_date


def analyze_workload(tasks: list[dict], settings: dict, today: date | None = None) -> dict:
    """
    Compute comprehensive workload metrics, summary text, and chart datasets
    from the user's actual database tasks.
    """
    if today is None:
        today = date.today()

    available_hours = float(settings.get("available_hours", 8.0))

    total_tasks = len(tasks)
    pending_list = [t for t in tasks if t["status"] == "Pending"]
    in_progress_list = [t for t in tasks if t["status"] == "In Progress"]
    completed_list = [t for t in tasks if t["status"] == "Completed"]
    active_list = [t for t in tasks if t["status"] != "Completed"]

    overdue_list = []
    due_today_list = []
    due_week_list = []

    for task in active_list:
        info = evaluate_deadline(task, today=today)
        if info["is_overdue"]:
            overdue_list.append(task)
        if info["is_due_today"]:
            due_today_list.append(task)
        if info["days_remaining"] <= 7:
            due_week_list.append(task)

    completion_percentage = round((len(completed_list) / total_tasks) * 100, 1) if total_tasks > 0 else 0.0

    total_estimated_hours = round(sum(float(t["estimated_duration"]) for t in tasks), 2)
    pending_workload_hours = round(sum(float(t["estimated_duration"]) for t in active_list), 2)
    daily_workload_hours = round(sum(float(t["estimated_duration"]) for t in due_today_list), 2)
    weekly_workload_hours = round(sum(float(t["estimated_duration"]) for t in due_week_list), 2)

    high_priority_pending = [t for t in active_list if t["priority"] == "High"]

    pending_count = len(active_list)
    summary_text = (
        f"You have {pending_count} pending task{'s' if pending_count != 1 else ''} "
        f"requiring approximately {pending_workload_hours} hour{'s' if pending_workload_hours != 1 else ''} of work."
    )

    overload_warning = None
    if daily_workload_hours > available_hours:
        overload_warning = (
            f"Warning: Tasks due today require {daily_workload_hours}h, which exceeds your "
            f"daily available limit of {available_hours}h."
        )
    elif pending_workload_hours > available_hours:
        overload_warning = (
            f"Heads up: Total pending workload ({pending_workload_hours}h) exceeds a single day's "
            f"available hours ({available_hours}h). Review your Smart Schedule to spread tasks out."
        )

    # Priority distribution (all tasks & active tasks)
    priority_counts = {
        "High": sum(1 for t in tasks if t["priority"] == "High"),
        "Medium": sum(1 for t in tasks if t["priority"] == "Medium"),
        "Low": sum(1 for t in tasks if t["priority"] == "Low"),
    }

    # 7-day productivity chart (last 6 days + today)
    weekly_labels = []
    weekly_completed = []
    weekly_due = []

    for offset in range(-6, 1):
        day = today + timedelta(days=offset)
        day_str = day.isoformat()
        weekly_labels.append(day.strftime("%a %d"))

        completed_on_day = 0
        for t in completed_list:
            comp_at = t.get("completed_at")
            if comp_at and comp_at[:10] == day_str:
                completed_on_day += 1

        due_on_day = sum(1 for t in tasks if t["deadline"] == day_str)
        weekly_completed.append(completed_on_day)
        weekly_due.append(due_on_day)

    # Category breakdown for workload analysis
    category_hours: dict[str, float] = {}
    for t in active_list:
        cat = t.get("category") or "General"
        category_hours[cat] = round(category_hours.get(cat, 0.0) + float(t["estimated_duration"]), 2)

    return {
        "total_tasks": total_tasks,
        "pending_tasks": len(pending_list),
        "in_progress_tasks": len(in_progress_list),
        "completed_tasks": len(completed_list),
        "active_tasks": pending_count,
        "overdue_tasks": len(overdue_list),
        "upcoming_deadlines_count": len(due_week_list),
        "completion_percentage": completion_percentage,
        "total_estimated_hours": total_estimated_hours,
        "pending_workload_hours": pending_workload_hours,
        "daily_workload_hours": daily_workload_hours,
        "weekly_workload_hours": weekly_workload_hours,
        "high_priority_pending_count": len(high_priority_pending),
        "available_hours": available_hours,
        "summary_text": summary_text,
        "overload_warning": overload_warning,
        "priority_counts": priority_counts,
        "weekly_labels": weekly_labels,
        "weekly_completed": weekly_completed,
        "weekly_due": weekly_due,
        "category_hours": category_hours,
    }
