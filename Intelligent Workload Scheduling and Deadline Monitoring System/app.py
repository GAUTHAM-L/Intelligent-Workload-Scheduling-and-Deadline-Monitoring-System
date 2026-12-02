import calendar as pycal
import re
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from config import Config
from models.db import close_db, init_db
from models.notification import (
    create_notification,
    delete_notification,
    get_notifications_by_user,
    get_unread_count,
    mark_all_notifications_read,
    mark_notification_read,
)
from models.task import (
    create_task,
    delete_task,
    get_task_by_id,
    get_tasks_by_user,
    seed_demo_tasks,
    update_task,
    update_task_status,
)
from models.user import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_settings,
    update_user_profile,
    update_user_settings,
    verify_password,
)
from services.deadline_monitor import (
    enrich_tasks_with_deadlines,
    get_deadline_summary,
    sync_deadline_notifications,
)
from services.scheduling import generate_daily_schedule
from services.workload_analyzer import analyze_workload

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    init_db(app)
    app.teardown_appcontext(close_db)

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            g.user = get_user_by_id(user_id)
            if g.user is None:
                session.clear()

    @app.context_processor
    def inject_globals():
        if g.user:
            unread_count = get_unread_count(g.user["user_id"])
            recent_notifications = get_notifications_by_user(g.user["user_id"], limit=6)
        else:
            unread_count = 0
            recent_notifications = []
        return {
            "current_user": g.user,
            "unread_notifications_count": unread_count,
            "recent_notifications": recent_notifications,
            "today_iso": date.today().isoformat(),
        }

    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if g.user is None:
                flash("Please log in to access your workspace.", "warning")
                return redirect(url_for("login"))
            return view(**kwargs)

        return wrapped_view

    # ------------------------------------------------------------------
    # Authentication Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        if g.user:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            error = None
            if len(full_name) < 2:
                error = "Full name must be at least 2 characters."
            elif not EMAIL_REGEX.match(email):
                error = "Please enter a valid email address."
            elif len(password) < 6:
                error = "Password must be at least 6 characters long."
            elif password != confirm_password:
                error = "Passwords do not match."
            elif get_user_by_email(email) is not None:
                error = "An account with this email already exists."

            if error:
                flash(error, "danger")
                return render_template("register.html", full_name=full_name, email=email)

            user_id = create_user(full_name, email, password)
            create_notification(
                user_id,
                "Welcome! Add your tasks or customize your working hours in Settings to generate your Smart Schedule.",
                "system",
                dedup_key=f"welcome:{user_id}",
            )
            session.clear()
            session["user_id"] = user_id
            session.permanent = True
            flash("Account created successfully! Welcome to your dashboard.", "success")
            return redirect(url_for("dashboard"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            user = get_user_by_email(email)
            if user is None or not verify_password(user, password):
                flash("Invalid email address or password.", "danger")
                return render_template("login.html", email=email)

            session.clear()
            session["user_id"] = user["user_id"]
            session.permanent = True
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out securely.", "info")
        return redirect(url_for("login"))

    # ------------------------------------------------------------------
    # Dashboard Route
    # ------------------------------------------------------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        user_id = g.user["user_id"]
        tasks = get_tasks_by_user(user_id, sort_by="deadline_asc")
        settings = get_user_settings(user_id)

        sync_deadline_notifications(user_id, tasks)
        workload = analyze_workload(tasks, settings)
        deadline_summary = get_deadline_summary(tasks)
        schedule_data = generate_daily_schedule(tasks, settings)

        upcoming_tasks = [
            t for t in deadline_summary["all_tasks"] if t["status"] != "Completed"
        ][:6]

        return render_template(
            "dashboard.html",
            workload=workload,
            deadline_summary=deadline_summary,
            schedule_data=schedule_data,
            upcoming_tasks=upcoming_tasks,
            settings=settings,
        )

    # ------------------------------------------------------------------
    # Task Management Routes
    # ------------------------------------------------------------------
    def _validate_task_form(form):
        title = form.get("title", "").strip()
        description = form.get("description", "").strip()
        category = form.get("category", "General").strip() or "General"
        priority = form.get("priority", "Medium")
        start_date_str = form.get("start_date", "")
        deadline_str = form.get("deadline", "")
        duration_str = form.get("estimated_duration", "")
        status = form.get("status", "Pending")

        errors = []
        if not title:
            errors.append("Task title is required.")
        elif len(title) > 120:
            errors.append("Task title must be 120 characters or fewer.")

        if priority not in ("High", "Medium", "Low"):
            errors.append("Invalid priority selected.")

        if status not in ("Pending", "In Progress", "Completed"):
            errors.append("Invalid status selected.")

        try:
            start_dt = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except ValueError:
            start_dt = None
            errors.append("Valid start date is required (YYYY-MM-DD).")

        try:
            deadline_dt = datetime.strptime(deadline_str, "%Y-%m-%d").date()
        except ValueError:
            deadline_dt = None
            errors.append("Valid deadline date is required (YYYY-MM-DD).")

        if start_dt and deadline_dt and deadline_dt < start_dt:
            errors.append("Deadline cannot be earlier than the start date.")

        try:
            duration = float(duration_str)
            if duration <= 0 or duration > 100:
                errors.append("Estimated duration must be between 0.25 and 100 hours.")
        except (ValueError, TypeError):
            duration = 0.0
            errors.append("Estimated duration must be a valid number.")

        data = {
            "title": title,
            "description": description,
            "category": category,
            "priority": priority,
            "start_date": start_date_str,
            "deadline": deadline_str,
            "estimated_duration": duration,
            "status": status,
        }
        return errors, data

    @app.route("/tasks")
    @login_required
    def tasks():
        user_id = g.user["user_id"]
        search = request.args.get("q", "").strip()
        priority_filter = request.args.get("priority", "").strip()
        status_filter = request.args.get("status", "").strip()
        sort_by = request.args.get("sort", "deadline_asc").strip()

        raw_tasks = get_tasks_by_user(
            user_id,
            search=search,
            priority_filter=priority_filter,
            status_filter=status_filter,
            sort_by=sort_by,
        )
        enriched_tasks = enrich_tasks_with_deadlines(raw_tasks)

        return render_template(
            "tasks.html",
            tasks=enriched_tasks,
            search=search,
            priority_filter=priority_filter,
            status_filter=status_filter,
            sort_by=sort_by,
        )

    @app.route("/tasks/add", methods=["GET", "POST"])
    @login_required
    def add_task():
        user_id = g.user["user_id"]
        if request.method == "POST":
            errors, data = _validate_task_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template("add_task.html", task=data, is_edit=False)

            task_id = create_task(
                user_id=user_id,
                title=data["title"],
                description=data["description"],
                category=data["category"],
                priority=data["priority"],
                start_date=data["start_date"],
                deadline=data["deadline"],
                estimated_duration=data["estimated_duration"],
                status=data["status"],
            )
            create_notification(
                user_id,
                f"New task added: '{data['title']}' (Priority: {data['priority']}, Due: {data['deadline']}).",
                "scheduled",
                dedup_key=f"created:{task_id}",
            )
            sync_deadline_notifications(user_id, get_tasks_by_user(user_id))
            flash("Task created successfully!", "success")
            return redirect(url_for("tasks"))

        default_task = {
            "title": "",
            "description": "",
            "category": "Academic",
            "priority": "Medium",
            "start_date": date.today().isoformat(),
            "deadline": (date.today() + timedelta(days=1)).isoformat(),
            "estimated_duration": "2.0",
            "status": "Pending",
        }
        return render_template("add_task.html", task=default_task, is_edit=False)

    @app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_task(task_id):
        user_id = g.user["user_id"]
        existing = get_task_by_id(task_id, user_id)
        if not existing:
            flash("Task not found or access denied.", "danger")
            return redirect(url_for("tasks"))

        if request.method == "POST":
            errors, data = _validate_task_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "danger")
                data["task_id"] = task_id
                return render_template("add_task.html", task=data, is_edit=True)

            update_task(
                task_id=task_id,
                user_id=user_id,
                title=data["title"],
                description=data["description"],
                category=data["category"],
                priority=data["priority"],
                start_date=data["start_date"],
                deadline=data["deadline"],
                estimated_duration=data["estimated_duration"],
                status=data["status"],
            )
            if data["status"] == "Completed" and existing["status"] != "Completed":
                create_notification(
                    user_id,
                    f"Task completed: '{data['title']}'. Great job!",
                    "completed",
                    dedup_key=f"completed:{task_id}:{date.today().isoformat()}",
                )
            sync_deadline_notifications(user_id, get_tasks_by_user(user_id))
            flash("Task updated successfully!", "success")
            return redirect(url_for("tasks"))

        return render_template("add_task.html", task=existing, is_edit=True)

    @app.route("/tasks/<int:task_id>/status", methods=["POST"])
    @login_required
    def change_task_status(task_id):
        user_id = g.user["user_id"]
        new_status = request.form.get("status", "")
        task = get_task_by_id(task_id, user_id)
        if not task:
            flash("Task not found or access denied.", "danger")
            return redirect(url_for("tasks"))

        if update_task_status(task_id, user_id, new_status):
            if new_status == "Completed":
                create_notification(
                    user_id,
                    f"Task completed: '{task['title']}'. Great progress!",
                    "completed",
                    dedup_key=f"completed:{task_id}:{date.today().isoformat()}",
                )
            flash(f"Updated '{task['title']}' to {new_status}.", "success")
        else:
            flash("Invalid status value.", "danger")

        next_url = request.form.get("next") or request.referrer or url_for("tasks")
        return redirect(next_url)

    @app.route("/tasks/<int:task_id>/delete", methods=["POST"])
    @login_required
    def remove_task(task_id):
        user_id = g.user["user_id"]
        if delete_task(task_id, user_id):
            flash("Task deleted.", "info")
        else:
            flash("Task not found or access denied.", "danger")
        return redirect(url_for("tasks"))

    @app.route("/tasks/seed-demo", methods=["POST"])
    @login_required
    def load_demo_tasks():
        user_id = g.user["user_id"]
        count = seed_demo_tasks(user_id)
        sync_deadline_notifications(user_id, get_tasks_by_user(user_id))
        flash(f"Added {count} sample tasks so you can explore the Smart Scheduler.", "success")
        return redirect(request.referrer or url_for("dashboard"))

    # ------------------------------------------------------------------
    # Intelligent Scheduling Module
    # ------------------------------------------------------------------
    @app.route("/schedule")
    @login_required
    def schedule():
        user_id = g.user["user_id"]
        tasks = get_tasks_by_user(user_id)
        settings = get_user_settings(user_id)
        schedule_data = generate_daily_schedule(tasks, settings)

        return render_template(
            "schedule.html",
            schedule_data=schedule_data,
            settings=settings,
        )

    @app.route("/schedule/regenerate", methods=["POST"])
    @login_required
    def regenerate_schedule():
        user_id = g.user["user_id"]
        tasks = get_tasks_by_user(user_id)
        settings = get_user_settings(user_id)
        schedule_data = generate_daily_schedule(tasks, settings)
        count = len(schedule_data["scheduled_tasks"])

        create_notification(
            user_id,
            f"Daily schedule regenerated: {count} task(s) scheduled within your {schedule_data['available_hours']}h working window.",
            "scheduled",
            dedup_key=None,
        )
        flash("Smart schedule regenerated based on your latest tasks and settings.", "success")
        return redirect(url_for("schedule"))

    # ------------------------------------------------------------------
    # Calendar Module
    # ------------------------------------------------------------------
    @app.route("/calendar")
    @login_required
    def calendar_view():
        user_id = g.user["user_id"]
        today = date.today()
        view_mode = request.args.get("view", "month")
        if view_mode not in ("month", "week"):
            view_mode = "month"

        try:
            year = int(request.args.get("year", today.year))
            month = int(request.args.get("month", today.month))
            if month < 1 or month > 12:
                month = today.month
        except ValueError:
            year, month = today.year, today.month

        raw_tasks = get_tasks_by_user(user_id, sort_by="deadline_asc")
        enriched = enrich_tasks_with_deadlines(raw_tasks, today=today)

        tasks_by_date: dict[str, list[dict]] = {}
        for t in enriched:
            tasks_by_date.setdefault(t["deadline"], []).append(t)

        # Month grid
        cal = pycal.Calendar(firstweekday=6)  # Sunday first
        month_weeks = []
        for week in cal.monthdatescalendar(year, month):
            week_cells = []
            for d in week:
                d_str = d.isoformat()
                week_cells.append(
                    {
                        "date": d,
                        "iso": d_str,
                        "in_month": d.month == month,
                        "is_today": d == today,
                        "tasks": tasks_by_date.get(d_str, []),
                    }
                )
            month_weeks.append(week_cells)

        # Prev / Next month
        first_of_month = date(year, month, 1)
        prev_month_date = first_of_month - timedelta(days=1)
        next_month_date = (first_of_month + timedelta(days=32)).replace(day=1)

        # Week grid (for weekly view)
        week_start_param = request.args.get("week_start")
        try:
            week_start = datetime.strptime(week_start_param, "%Y-%m-%d").date() if week_start_param else today - timedelta(days=(today.weekday() + 1) % 7)
        except ValueError:
            week_start = today - timedelta(days=(today.weekday() + 1) % 7)

        week_days = []
        for i in range(7):
            d = week_start + timedelta(days=i)
            d_str = d.isoformat()
            week_days.append(
                {
                    "date": d,
                    "iso": d_str,
                    "day_name": d.strftime("%A"),
                    "label": d.strftime("%b %d"),
                    "is_today": d == today,
                    "tasks": tasks_by_date.get(d_str, []),
                }
            )

        return render_template(
            "calendar.html",
            view_mode=view_mode,
            year=year,
            month=month,
            month_name=pycal.month_name[month],
            month_weeks=month_weeks,
            prev_year=prev_month_date.year,
            prev_month=prev_month_date.month,
            next_year=next_month_date.year,
            next_month=next_month_date.month,
            week_days=week_days,
            week_start=week_start.isoformat(),
            prev_week_start=(week_start - timedelta(days=7)).isoformat(),
            next_week_start=(week_start + timedelta(days=7)).isoformat(),
            today_tasks=tasks_by_date.get(today.isoformat(), []),
            today_iso=today.isoformat(),
        )

    # ------------------------------------------------------------------
    # Notifications Module
    # ------------------------------------------------------------------
    @app.route("/notifications")
    @login_required
    def notifications():
        user_id = g.user["user_id"]
        tasks = get_tasks_by_user(user_id)
        sync_deadline_notifications(user_id, tasks)
        items = get_notifications_by_user(user_id, limit=100)
        return render_template("notifications.html", notifications=items)

    @app.route("/notifications/<int:notification_id>/read", methods=["POST"])
    @login_required
    def read_notification(notification_id):
        mark_notification_read(notification_id, g.user["user_id"])
        return redirect(request.referrer or url_for("notifications"))

    @app.route("/notifications/read-all", methods=["POST"])
    @login_required
    def read_all_notifications():
        mark_all_notifications_read(g.user["user_id"])
        flash("All notifications marked as read.", "info")
        return redirect(request.referrer or url_for("notifications"))

    @app.route("/notifications/<int:notification_id>/delete", methods=["POST"])
    @login_required
    def remove_notification(notification_id):
        delete_notification(notification_id, g.user["user_id"])
        return redirect(request.referrer or url_for("notifications"))

    # ------------------------------------------------------------------
    # Workload Analysis Module
    # ------------------------------------------------------------------
    @app.route("/workload")
    @login_required
    def workload():
        user_id = g.user["user_id"]
        tasks = get_tasks_by_user(user_id)
        settings = get_user_settings(user_id)
        workload_data = analyze_workload(tasks, settings)
        deadline_summary = get_deadline_summary(tasks)
        high_priority_tasks = [
            t for t in deadline_summary["all_tasks"]
            if t["status"] != "Completed" and t["priority"] == "High"
        ]
        return render_template(
            "workload.html",
            workload=workload_data,
            deadline_summary=deadline_summary,
            high_priority_tasks=high_priority_tasks,
            settings=settings,
        )

    # ------------------------------------------------------------------
    # User Settings Module
    # ------------------------------------------------------------------
    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        user_id = g.user["user_id"]
        current_settings = get_user_settings(user_id)

        if request.method == "POST":
            form_type = request.form.get("form_type", "schedule")

            if form_type == "profile":
                full_name = request.form.get("full_name", "").strip()
                email = request.form.get("email", "").strip().lower()
                if len(full_name) < 2:
                    flash("Full name must be at least 2 characters.", "danger")
                elif not EMAIL_REGEX.match(email):
                    flash("Please enter a valid email address.", "danger")
                else:
                    existing = get_user_by_email(email)
                    if existing and existing["user_id"] != user_id:
                        flash("That email is already used by another account.", "danger")
                    else:
                        update_user_profile(user_id, full_name, email)
                        flash("Profile updated successfully.", "success")
                        return redirect(url_for("settings"))

            else:
                work_start = request.form.get("work_start_time", "09:00")
                work_end = request.form.get("work_end_time", "17:00")
                pref = request.form.get("scheduling_preference", "balanced")
                try:
                    available_hours = float(request.form.get("available_hours", 8.0))
                except ValueError:
                    available_hours = -1.0

                valid_prefs = ("balanced", "urgent_first", "high_priority_first", "quick_wins")
                if available_hours <= 0 or available_hours > 24:
                    flash("Available working hours must be between 0.5 and 24.", "danger")
                elif pref not in valid_prefs:
                    flash("Invalid scheduling preference selected.", "danger")
                elif work_end <= work_start:
                    flash("Working end time must be after working start time.", "danger")
                else:
                    update_user_settings(user_id, work_start, work_end, available_hours, pref)
                    flash("Working hours and scheduling preferences saved!", "success")
                    return redirect(url_for("settings"))

        return render_template(
            "settings.html",
            settings=get_user_settings(user_id),
        )

    # ------------------------------------------------------------------
    # JSON Health / API Endpoint
    # ------------------------------------------------------------------
    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500, message="An unexpected error occurred."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
