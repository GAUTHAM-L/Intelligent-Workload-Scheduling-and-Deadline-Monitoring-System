from datetime import date, datetime, timedelta
from services.deadline_monitor import evaluate_deadline

PRIORITY_WEIGHTS = {
    "High": 30.0,
    "Medium": 18.0,
    "Low": 8.0,
}


def _parse_time_to_minutes(time_str: str, default_minutes: int) -> int:
    """Convert HH:MM string to minutes since midnight."""
    try:
        parts = time_str.strip().split(":")
        hours = int(parts[0])
        minutes = int(parts[1])
        if 0 <= hours < 24 and 0 <= minutes < 60:
            return hours * 60 + minutes
    except (ValueError, IndexError, AttributeError):
        pass
    return default_minutes


def _format_minutes_to_clock(total_minutes: int) -> str:
    """Format minutes since midnight to a readable 12-hour clock string (e.g., 09:30 AM)."""
    total_minutes = total_minutes % (24 * 60)
    dt = datetime.combine(date.today(), datetime.min.time()) + timedelta(minutes=total_minutes)
    return dt.strftime("%I:%M %p")


def _calculate_urgency_score(days_remaining: int) -> float:
    """Compute urgency score based on deadline proximity."""
    if days_remaining < 0:
        # Overdue tasks get highest urgency, increasing slightly with days overdue
        return 50.0 + min(abs(days_remaining) * 2.0, 15.0)
    if days_remaining == 0:
        return 42.0
    if days_remaining == 1:
        return 32.0
    if days_remaining == 2:
        return 24.0
    if days_remaining <= 4:
        return 16.0
    if days_remaining <= 7:
        return 10.0
    return max(2.0, 8.0 - (days_remaining - 7) * 0.5)


def _score_task(task: dict, deadline_info: dict, available_hours: float, preference: str) -> tuple[float, str]:
    """
    Compute intelligent priority score and human-readable reasoning for a task.
    """
    priority = task["priority"]
    days_remaining = deadline_info["days_remaining"]
    duration = float(task["estimated_duration"])
    status = task["status"]

    priority_score = PRIORITY_WEIGHTS.get(priority, 10.0)
    urgency_score = _calculate_urgency_score(days_remaining)

    # Preference multipliers
    if preference == "urgent_first":
        urgency_score *= 1.35
    elif preference == "high_priority_first":
        priority_score *= 1.35
    elif preference == "quick_wins":
        # Bonus for shorter tasks that can be cleared quickly
        pass

    continuity_bonus = 6.0 if status == "In Progress" else 0.0

    # Time-fit factor: tasks that fit comfortably within available hours get a slight boost,
    # while oversized tasks are still weighted by urgency/priority.
    if preference == "quick_wins":
        duration_score = max(0.0, (6.0 - min(duration, 6.0)) * 2.5)
    else:
        duration_score = 4.0 if duration <= available_hours else -4.0

    total_score = round(priority_score + urgency_score + continuity_bonus + duration_score, 2)

    # Build clear explanation of why this task is prioritized
    reasons = [f"{priority} priority"]
    if deadline_info["is_overdue"]:
        reasons.append(deadline_info["deadline_status"])
    elif deadline_info["is_due_today"]:
        reasons.append("Due today")
    elif deadline_info["is_due_tomorrow"]:
        reasons.append("Due tomorrow")
    elif days_remaining <= 3:
        reasons.append(f"Approaching deadline ({days_remaining} days left)")
    else:
        reasons.append(f"Due in {days_remaining} days")

    if status == "In Progress":
        reasons.append("Already in progress")
    if duration <= 2.0:
        reasons.append("Quick to complete")
    elif duration >= 4.0:
        reasons.append("Requires extended focus block")

    return total_score, " • ".join(reasons)


def generate_daily_schedule(tasks: list[dict], settings: dict, today: date | None = None) -> dict:
    """
    Generate an optimized daily schedule for the user.

    Algorithm:
    1. Exclude Completed tasks.
    2. Evaluate deadline proximity and compute a composite score from priority,
       urgency, in-progress continuity, and duration fit.
    3. Sort tasks by score descending, then deadline ascending, then duration ascending.
    4. Allocate tasks sequentially within the user's working hours window
       (work_start_time -> work_end_time) capped by available_hours.
    5. Defer tasks that do not fit into remaining available working hours.
    """
    if today is None:
        today = date.today()

    work_start_str = settings.get("work_start_time", "09:00")
    work_end_str = settings.get("work_end_time", "17:00")
    configured_available = float(settings.get("available_hours", 8.0))
    preference = settings.get("scheduling_preference", "balanced")

    start_minutes = _parse_time_to_minutes(work_start_str, 9 * 60)
    end_minutes = _parse_time_to_minutes(work_end_str, 17 * 60)
    if end_minutes <= start_minutes:
        end_minutes = start_minutes + int(configured_available * 60)

    window_hours = (end_minutes - start_minutes) / 60.0
    effective_available_hours = round(min(configured_available, window_hours), 2)
    effective_available_minutes = int(round(effective_available_hours * 60))

    active_tasks = [t for t in tasks if t["status"] != "Completed"]

    scored_candidates = []
    for task in active_tasks:
        deadline_info = evaluate_deadline(task, today=today)
        score, reason = _score_task(task, deadline_info, effective_available_hours, preference)
        scored_candidates.append(
            {
                "task": task,
                "deadline_info": deadline_info,
                "score": score,
                "reason": reason,
            }
        )

    # Sort highest score first; tie-break by earlier deadline, then shorter duration
    scored_candidates.sort(
        key=lambda item: (
            -item["score"],
            item["deadline_info"]["days_remaining"],
            float(item["task"]["estimated_duration"]),
        )
    )

    scheduled_tasks = []
    deferred_tasks = []
    used_minutes = 0
    current_minute = start_minutes

    for item in scored_candidates:
        task = item["task"]
        deadline_info = item["deadline_info"]
        duration_hours = float(task["estimated_duration"])
        duration_minutes = int(round(duration_hours * 60))
        remaining_minutes = effective_available_minutes - used_minutes

        entry_base = {
            "task_id": task["task_id"],
            "title": task["title"],
            "description": task["description"],
            "category": task["category"],
            "priority": task["priority"],
            "status": task["status"],
            "deadline": task["deadline"],
            "estimated_duration": duration_hours,
            "score": item["score"],
            "reason": item["reason"],
            "deadline_status": deadline_info["deadline_status"],
            "indicator": deadline_info["indicator"],
            "badge_class": deadline_info["badge_class"],
            "days_remaining": deadline_info["days_remaining"],
        }

        if duration_minutes <= remaining_minutes:
            slot_start = current_minute
            slot_end = current_minute + duration_minutes
            current_minute = slot_end
            used_minutes += duration_minutes

            scheduled_tasks.append(
                {
                    **entry_base,
                    "order": len(scheduled_tasks) + 1,
                    "start_time": _format_minutes_to_clock(slot_start),
                    "end_time": _format_minutes_to_clock(slot_end),
                }
            )
        else:
            remaining_hrs_rounded = round(remaining_minutes / 60.0, 2)
            defer_note = (
                f"Requires {duration_hours}h, but only {remaining_hrs_rounded}h remaining in today's "
                f"{effective_available_hours}h window."
            )
            deferred_tasks.append(
                {
                    **entry_base,
                    "defer_reason": defer_note,
                }
            )

    total_scheduled_hours = round(used_minutes / 60.0, 2)
    remaining_hours = round(max(0.0, effective_available_hours - total_scheduled_hours), 2)
    total_active_hours = round(sum(float(t["estimated_duration"]) for t in active_tasks), 2)

    overload_warning = None
    if total_active_hours > effective_available_hours:
        excess = round(total_active_hours - effective_available_hours, 2)
        overload_warning = (
            f"Your active workload ({total_active_hours}h) exceeds your daily available "
            f"working hours ({effective_available_hours}h) by {excess}h. Lower-urgency tasks "
            f"have been deferred to keep your day realistic."
        )

    return {
        "scheduled_tasks": scheduled_tasks,
        "deferred_tasks": deferred_tasks,
        "total_scheduled_hours": total_scheduled_hours,
        "available_hours": effective_available_hours,
        "remaining_hours": remaining_hours,
        "total_active_hours": total_active_hours,
        "work_start_label": _format_minutes_to_clock(start_minutes),
        "work_end_label": _format_minutes_to_clock(end_minutes),
        "preference": preference,
        "overload_warning": overload_warning,
    }
