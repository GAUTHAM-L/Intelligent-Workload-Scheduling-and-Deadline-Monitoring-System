# Intelligent Workload Scheduling and Deadline Monitoring System

A full-stack web application built with **Python (Flask)**, **SQLite**, **Bootstrap 5**, and **Chart.js** that helps students, employees, and professionals organize tasks, monitor deadlines, analyze workloads, and automatically generate an optimized daily schedule.

## Features

- **User Authentication**: Secure registration, login, logout, password hashing (`werkzeug.security`), and per-user session isolation.
- **Dynamic Dashboard**: Real-time KPI cards (Total, Pending, In Progress, Completed, Overdue, Workload Hours), completion progress bar, weekly productivity bar chart, priority distribution doughnut chart, today's recommended schedule, and upcoming deadlines.
- **Task Management**: Create, edit, delete, search, filter by priority/status, and sort tasks with full server-side validation. Includes an optional "Load Sample Demo Tasks" button.
- **Intelligent Task Scheduling Algorithm**: Analyzes task priority, deadline proximity, estimated duration, in-progress continuity, and the user's configured working hours/preferences to recommend an ordered, time-slotted daily schedule and defer excess tasks.
- **Deadline Monitoring**: Automatic status evaluation with color-coded visual indicators (Green: Completed, Blue: Upcoming, Orange: Approaching/Due Today/Tomorrow, Red: Overdue).
- **In-App Notifications**: Deduplicated alerts for overdue tasks, tasks due today/tomorrow, newly scheduled tasks, and completed tasks, accessible via the topbar bell panel and the Notifications page.
- **Workload Analysis**: Pending, daily, and weekly workload hour calculations, category breakdown chart, high-priority task tracking, and overload warnings.
- **Calendar Interface**: Monthly and weekly deadline views with priority-colored task chips.
- **User Settings**: Customizable working start/end times, daily available hours, scheduling preference (`balanced`, `urgent_first`, `high_priority_first`, `quick_wins`), and profile updates.

## Project Structure

```text
intelligent-workload-scheduler/
├── app.py
├── config.py
├── requirements.txt
├── models/
│   ├── db.py
│   ├── user.py
│   ├── task.py
│   └── notification.py
├── services/
│   ├── scheduling.py
│   ├── deadline_monitor.py
│   └── workload_analyzer.py
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── tasks.html
│   ├── add_task.html
│   ├── schedule.html
│   ├── calendar.html
│   ├── notifications.html
│   ├── workload.html
│   ├── settings.html
│   └── error.html
├── static/
│   ├── css/style.css
│   ├── js/script.js
│   └── images/
├── tests/
│   └── test_app.py
└── README.md
```

## Local Installation & Running

1. **Clone or open the project folder**:
   ```bash
   cd "Intelligent Workload Scheduling and Deadline Monitoring System"
   ```
2. **Create and activate a virtual environment (recommended)**:
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # macOS/Linux:
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the application**:
   ```bash
   python app.py
   ```
5. Open your browser to `http://127.0.0.1:5000`.

## Running Tests

```bash
pytest -v
```

## GitHub Upload Instructions

1. Initialize Git and commit your code:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Intelligent Workload Scheduling and Deadline Monitoring System"
   ```
2. Create a new repository on GitHub (e.g. `intelligent-workload-scheduler`).
3. Link and push:
   ```bash
   git branch -M main
   git remote add origin https://github.com/<your-username>/intelligent-workload-scheduler.git
   git push -u origin main
   ```

## Render Deployment Instructions (Free Tier)

1. Sign in to [Render](https://render.com) and click **New +** -> **Web Service**.
2. Connect your GitHub repository (`intelligent-workload-scheduler`).
3. Configure the service:
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
4. Add Environment Variables under **Environment**:
   - `SECRET_KEY`: a strong random string
5. Click **Create Web Service**. Once deployed, Render will provide your live URL.

> **Note on Render Free Tier**: Ephemeral local disk storage resets when a free-tier instance spins down/redeploys, so SQLite data is not persisted across redeploys unless mounted on a persistent disk or migrated to PostgreSQL.
