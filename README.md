<div align="center">

# 🚀 Intelligent Workload Scheduling & Deadline Monitoring System

### Plan Smarter. Prioritize Better. Never Miss a Deadline.

A smart productivity web application designed to help students, employees and professionals organize tasks, manage workloads, monitor deadlines and generate optimized daily schedules.

[![Live Demo](https://img.shields.io/badge/🌐-Live_Demo-success?style=for-the-badge)](https://intelligent-workload-scheduling-and.onrender.com/login)
[![Python](https://img.shields.io/badge/Python-3.x-blue?style=flat-square&logo=python)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-Backend-black?style=flat-square&logo=flask)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-blue?style=flat-square&logo=sqlite)](https://www.sqlite.org/)

</div>

---

## 🌐 Live Application

**Try the application here:**

👉 https://intelligent-workload-scheduling-and.onrender.com/login

---

## 📌 About the Project

The Intelligent Workload Scheduling and Deadline Monitoring System is a full-stack web application developed to improve task organization and time management.

The application allows users to create tasks, assign priorities, set deadlines and estimate completion time.

The system analyzes task priority, deadline proximity, estimated duration and available working hours to recommend an optimized daily schedule.

It also monitors upcoming deadlines, identifies overdue tasks and provides workload analysis through an interactive dashboard.

## 🎯 Project Objectives

- Simplify daily task management.
- Automatically prioritize important tasks.
- Generate intelligent daily schedules.
- Monitor approaching and missed deadlines.
- Analyze pending workload.
- Improve productivity and time utilization.

---

## ✨ Key Features

### 🔐 1. User Authentication
- User registration and login.
- Secure password hashing.
- Session management.
- Individual user dashboards.

### 📊 2. Dynamic Dashboard
- Total tasks.
- Pending tasks.
- Completed tasks.
- Overdue tasks.
- Workload statistics.
- Productivity charts.

### 📝 3. Task Management
- Create new tasks.
- Edit and delete tasks.
- Set task priorities.
- Assign deadlines.
- Estimate completion duration.
- Search and filter tasks.

### 🧠 4. Intelligent Task Scheduling
- Automatically prioritizes tasks.
- Analyzes approaching deadlines.
- Considers estimated completion time.
- Generates recommended daily schedules.
- Suggests appropriate task order.

### ⏰ 5. Deadline Monitoring
- Identifies upcoming deadlines.
- Highlights tasks due today.
- Detects overdue tasks.
- Calculates remaining time.
- Displays deadline status.

### 🔔 6. Notification System
- Upcoming deadline notifications.
- Overdue task alerts.
- Task completion notifications.
- Schedule-related notifications.

### 📈 7. Workload Analysis
- Calculates pending workload hours.
- Displays daily and weekly workload.
- Tracks completed activities.
- Identifies workload overload.

### 🗓️ 8. Calendar Management
- Monthly calendar view.
- Weekly task view.
- Deadline-based task display.
- Priority-based visual indicators.

### ⚙️ 9. User Settings
- Customize working hours.
- Set available daily hours.
- Choose scheduling preferences.
- Update profile information.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Bootstrap 5 |
| Backend | Python Flask |
| Database | SQLite |
| Charts | Chart.js |
| Scheduling Algorithm | Python |
| Deployment | Render |
| Version Control | GitHub |

---

## 🧠 Intelligent Scheduling Algorithm

The scheduling module is the core functionality of this project.

It analyzes:

1. Task priority.
2. Deadline proximity.
3. Estimated completion duration.
4. Available working hours.
5. Task completion status.

Based on these factors, the system generates a recommended task schedule.

### Example

| Task | Priority | Deadline | Duration |
|---|---|---|---|
| Java Assignment | High | Tomorrow | 2 Hours |
| Project Report | Medium | 3 Days | 4 Hours |
| Seminar Preparation | High | 2 Days | 3 Hours |

The system analyzes the tasks and recommends an appropriate order for completion.

---

## 📂 Project Structure

```text
Intelligent-Workload-Scheduling-System/
│
├── app.py
├── config.py
├── requirements.txt
├── database.db
│
├── models/
│   ├── db.py
│   ├── user.py
│   ├── task.py
│   └── notification.py
│
├── services/
│   ├── scheduling.py
│   ├── deadline_monitor.py
│   └── workload_analyzer.py
│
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
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── script.js
│   └── images/
│
├── tests/
│   └── test_app.py
│
└── README.md
```

---

## 💻 Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/GAUTHAM-L/Intelligent-Workload-Scheduling-and-Deadline-Monitoring-System.git
```

### Step 2: Navigate to the Application Folder

```bash
cd "Intelligent-Workload-Scheduling-and-Deadline-Monitoring-System/Intelligent Workload Scheduling and Deadline Monitoring System"
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

For Linux/macOS:

```bash
source venv/bin/activate
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run the Application

```bash
python app.py
```

### Step 7: Open in Browser

```text
http://127.0.0.1:5000
```

---

## 🧪 Testing

Run the following command to execute the test cases:

```bash
pytest -v
```

---

## ☁️ Deployment

The application is deployed using Render.

**Deployment Configuration:**

| Setting | Value |
|---|---|
| Runtime | Python 3 |
| Root Directory | Intelligent Workload Scheduling and Deadline Monitoring System |
| Build Command | pip install -r requirements.txt |
| Start Command | gunicorn app:app |

Configure the following environment variable:

```text
SECRET_KEY=your_random_secret_key
```

**Live Website:**

https://intelligent-workload-scheduling-and.onrender.com/login

---

## 🔮 Future Enhancements

- AI-based personalized task recommendations.
- Email and push notifications.
- Advanced schedule optimization.
- Recurring task management.
- External calendar integration.
- Productivity report downloads.
- Machine learning-based workload prediction.

---

## 👨‍💻 Project Information

**Project Title:** Intelligent Workload Scheduling and Deadline Monitoring System

**Domain:** Full-Stack Web Development

**Backend:** Python Flask

**Database:** SQLite

**Frontend:** HTML, CSS, JavaScript and Bootstrap

**Deployment:** Render

---

<div align="center">

## ⭐ Thank You for Visiting!

### Plan Your Work. Manage Your Time. Achieve Your Goals.

🌐 [Live Application](https://intelligent-workload-scheduling-and.onrender.com/login)

💻 [GitHub Repository](https://github.com/GAUTHAM-L/Intelligent-Workload-Scheduling-and-Deadline-Monitoring-System)

</div>
