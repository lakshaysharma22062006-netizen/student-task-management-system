"""Database layer: all SQLite queries live here (simple CRUD functions).

Upgrade note: init_db() is also a *migration*. It keeps your existing users and
tasks and only adds the new tables / columns that the upgraded app needs.
"""
import sqlite3
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    deadline TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    message TEXT NOT NULL,
    created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'info',
    is_read INTEGER NOT NULL DEFAULT 0,
    created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    color TEXT NOT NULL DEFAULT '#6366f1',
    UNIQUE (user_id, name),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    topic TEXT DEFAULT '',
    study_date TEXT NOT NULL,
    duration INTEGER NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (subject_id) REFERENCES subjects (id)
);
"""

# Columns added by the upgrade (old databases get them via ALTER TABLE).
NEW_COLUMNS = {
    "users": [("theme", "TEXT DEFAULT 'light'"), ("course", "TEXT DEFAULT ''"),
              ("college", "TEXT DEFAULT ''"), ("daily_goal", "INTEGER DEFAULT 120"),
              ("show_quotes", "INTEGER DEFAULT 1")],
    "tasks": [("start_date", "TEXT"), ("completed_date", "TEXT")],
}
PRIORITY_ORDER = "CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END"


def get_conn(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path):
    conn = get_conn(path)
    conn.executescript(SCHEMA)
    for table, cols in NEW_COLUMNS.items():
        existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, ddl in cols:
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
    # Old completed tasks had no completion date: use their created date.
    conn.execute("UPDATE tasks SET completed_date = substr(created_date, 1, 10) "
                 "WHERE status = 'Completed' AND completed_date IS NULL")
    conn.commit()
    conn.close()


def _run(path, sql, params=(), one=False, write=False):
    """Small helper: run one query and close the connection."""
    conn = get_conn(path)
    try:
        cur = conn.execute(sql, params)
        if write:
            conn.commit()
            return cur
        return cur.fetchone() if one else cur.fetchall()
    finally:
        conn.close()


# ---------- Users ----------
def create_user(path, name, email, password_hash):
    try:
        return _run(path, "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, password_hash), write=True).lastrowid
    except sqlite3.IntegrityError:
        return None  # email already exists


def get_user_by_email(path, email):
    return _run(path, "SELECT * FROM users WHERE email = ?", (email,), one=True)


def get_user(path, user_id):
    return _run(path, "SELECT * FROM users WHERE id = ?", (user_id,), one=True)


def update_user_name(path, user_id, name):
    _run(path, "UPDATE users SET name = ? WHERE id = ?", (name, user_id), write=True)


def update_user_details(path, user_id, name, course, college):
    _run(path, "UPDATE users SET name = ?, course = ?, college = ? WHERE id = ?",
         (name, course, college, user_id), write=True)


def update_settings(path, user_id, theme, daily_goal, show_quotes):
    _run(path, "UPDATE users SET theme = ?, daily_goal = ?, show_quotes = ? WHERE id = ?",
         (theme, daily_goal, show_quotes, user_id), write=True)


def update_theme(path, user_id, theme):
    _run(path, "UPDATE users SET theme = ? WHERE id = ?", (theme, user_id), write=True)


def update_password(path, user_id, password_hash):
    _run(path, "UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id), write=True)


# ---------- Tasks ----------
def add_task(path, user_id, title, description, category, priority, deadline,
             start_date=None, status="Pending"):
    done = date.today().isoformat() if status == "Completed" else None
    return _run(path,
                "INSERT INTO tasks (user_id, title, description, category, priority, deadline, "
                "start_date, status, completed_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, title, description, category, priority, deadline,
                 start_date or None, status, done), write=True).lastrowid


def get_task(path, user_id, task_id):
    """Returns the task only if it belongs to this user."""
    return _run(path, "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
                (task_id, user_id), one=True)


def list_tasks(path, user_id, search="", category="", priority="", status="",
               sort="deadline", order="asc", due=""):
    sql = "SELECT * FROM tasks WHERE user_id = ?"
    params = [user_id]
    if search:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    if priority:
        sql += " AND priority = ?"
        params.append(priority)
    if status:
        sql += " AND status = ?"
        params.append(status)
    today = date.today()
    if due == "overdue":
        sql += " AND status != 'Completed' AND deadline < ?"
        params.append(today.isoformat())
    elif due == "today":
        sql += " AND deadline = ?"
        params.append(today.isoformat())
    elif due == "week":
        sql += " AND deadline BETWEEN ? AND ?"
        params += [today.isoformat(), (today + timedelta(days=7)).isoformat()]
    direction = "DESC" if order == "desc" else "ASC"
    column = {"deadline": "deadline", "priority": PRIORITY_ORDER, "created": "id",
              "title": "title COLLATE NOCASE"}.get(sort, "deadline")
    sql += f" ORDER BY {column} {direction}, id DESC"
    return _run(path, sql, params)


def update_task(path, user_id, task_id, title, description, category, priority, deadline,
                start_date=None, **_ignored):
    cur = _run(path,
               "UPDATE tasks SET title=?, description=?, category=?, priority=?, deadline=?, "
               "start_date=? WHERE id = ? AND user_id = ?",
               (title, description, category, priority, deadline, start_date or None,
                task_id, user_id), write=True)
    return cur.rowcount > 0


def set_status(path, user_id, task_id, status):
    """Move a task to Pending / In Progress / Completed. Returns True if it existed."""
    done = date.today().isoformat() if status == "Completed" else None
    cur = _run(path, "UPDATE tasks SET status = ?, completed_date = ? WHERE id = ? AND user_id = ?",
               (status, done, task_id, user_id), write=True)
    return cur.rowcount > 0


def delete_task(path, user_id, task_id):
    cur = _run(path, "DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id), write=True)
    return cur.rowcount > 0


def toggle_task(path, user_id, task_id):
    task = get_task(path, user_id, task_id)
    if task is None:
        return False
    return set_status(path, user_id, task_id,
                      "Pending" if task["status"] == "Completed" else "Completed")


def get_stats(path, user_id):
    row = _run(path,
               "SELECT COUNT(*) AS total, "
               "COALESCE(SUM(status='Pending'),0) AS pending, "
               "COALESCE(SUM(status='Completed'),0) AS completed "
               "FROM tasks WHERE user_id = ?", (user_id,), one=True)
    return {"total": row["total"], "pending": row["pending"], "completed": row["completed"]}


def get_dashboard_stats(path, user_id):
    """Counts for the dashboard cards. 'pending' = everything not completed yet."""
    row = _run(path,
               "SELECT COUNT(*) AS total, "
               "COALESCE(SUM(status='Completed'),0) AS completed, "
               "COALESCE(SUM(status='In Progress'),0) AS in_progress, "
               "COALESCE(SUM(status!='Completed' AND deadline < ?),0) AS overdue, "
               "COALESCE(SUM(status!='Completed' AND deadline = ?),0) AS due_today, "
               "COALESCE(SUM(status='Completed' AND completed_date = ?),0) AS done_today "
               "FROM tasks WHERE user_id = ?",
               (date.today().isoformat(),) * 3 + (user_id,), one=True)
    total, completed = row["total"], row["completed"]
    return {"total": total, "completed": completed, "pending": total - completed,
            "in_progress": row["in_progress"], "overdue": row["overdue"],
            "due_today": row["due_today"], "done_today": row["done_today"],
            "percent": round(completed * 100 / total) if total else 0}


def get_upcoming(path, user_id, days=7):
    today = date.today()
    return _run(path,
                "SELECT * FROM tasks WHERE user_id = ? AND status != 'Completed' "
                "AND deadline BETWEEN ? AND ? ORDER BY deadline ASC, id ASC",
                (user_id, today.isoformat(), (today + timedelta(days=days)).isoformat()))


def get_overdue(path, user_id):
    return _run(path, "SELECT * FROM tasks WHERE user_id = ? AND status != 'Completed' "
                "AND deadline < ? ORDER BY deadline ASC",
                (user_id, date.today().isoformat()))


def recent_tasks(path, user_id, limit=5):
    return _run(path, "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit))


# ---------- Activities & notifications ----------
def log_activity(path, user_id, action, message):
    _run(path, "INSERT INTO activities (user_id, action, message) VALUES (?, ?, ?)",
         (user_id, action, message), write=True)


def recent_activities(path, user_id, limit=8):
    return _run(path, "SELECT * FROM activities WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit))


def add_notification(path, user_id, message, kind="success"):
    _run(path, "INSERT INTO notifications (user_id, message, kind) VALUES (?, ?, ?)",
         (user_id, message, kind), write=True)


def list_notifications(path, user_id, limit=30):
    return _run(path, "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit))


def mark_notifications_read(path, user_id):
    _run(path, "UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,), write=True)


def clear_notifications(path, user_id):
    _run(path, "DELETE FROM notifications WHERE user_id = ?", (user_id,), write=True)


def notification_count(path, user_id):
    """Unread event notifications + overdue tasks + tasks due within 2 days."""
    today = date.today()
    row = _run(path,
               "SELECT (SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0) AS unread, "
               "(SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status != 'Completed' AND deadline < ?) AS overdue, "
               "(SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status != 'Completed' AND deadline BETWEEN ? AND ?) AS soon",
               (user_id, user_id, today.isoformat(), user_id, today.isoformat(),
                (today + timedelta(days=2)).isoformat()), one=True)
    return row["unread"] + row["overdue"] + row["soon"]


# ---------- Calendar ----------
def calendar_items(path, user_id):
    tasks = _run(path, "SELECT id, title, category, priority, status, deadline, start_date "
                 "FROM tasks WHERE user_id = ?", (user_id,))
    sessions = _run(path, "SELECT s.id, s.topic, s.study_date, s.duration, s.completed, sub.name AS subject "
                    "FROM study_sessions s JOIN subjects sub ON sub.id = s.subject_id WHERE s.user_id = ?",
                    (user_id,))
    return [dict(t) for t in tasks], [dict(s) for s in sessions]


# ---------- Study planner ----------
def add_subject(path, user_id, name, color):
    try:
        return _run(path, "INSERT INTO subjects (user_id, name, color) VALUES (?, ?, ?)",
                    (user_id, name, color), write=True).lastrowid
    except sqlite3.IntegrityError:
        return None


def list_subjects(path, user_id):
    return _run(path, "SELECT * FROM subjects WHERE user_id = ? ORDER BY name COLLATE NOCASE", (user_id,))


def get_subject(path, user_id, subject_id):
    return _run(path, "SELECT * FROM subjects WHERE id = ? AND user_id = ?", (subject_id, user_id), one=True)


def delete_subject(path, user_id, subject_id):
    _run(path, "DELETE FROM study_sessions WHERE subject_id = ? AND user_id = ?", (subject_id, user_id), write=True)
    return _run(path, "DELETE FROM subjects WHERE id = ? AND user_id = ?", (subject_id, user_id),
                write=True).rowcount > 0


def add_session(path, user_id, subject_id, topic, study_date, duration):
    return _run(path, "INSERT INTO study_sessions (user_id, subject_id, topic, study_date, duration) "
                "VALUES (?, ?, ?, ?, ?)", (user_id, subject_id, topic, study_date, duration),
                write=True).lastrowid


def list_sessions(path, user_id, study_date):
    return _run(path, "SELECT s.*, sub.name AS subject, sub.color AS color FROM study_sessions s "
                "JOIN subjects sub ON sub.id = s.subject_id WHERE s.user_id = ? AND s.study_date = ? "
                "ORDER BY s.completed, s.id", (user_id, study_date))


def get_session(path, user_id, session_id):
    return _run(path, "SELECT s.*, sub.name AS subject FROM study_sessions s JOIN subjects sub "
                "ON sub.id = s.subject_id WHERE s.id = ? AND s.user_id = ?", (session_id, user_id), one=True)


def toggle_session(path, user_id, session_id):
    return _run(path, "UPDATE study_sessions SET completed = 1 - completed WHERE id = ? AND user_id = ?",
                (session_id, user_id), write=True).rowcount > 0


def delete_session(path, user_id, session_id):
    return _run(path, "DELETE FROM study_sessions WHERE id = ? AND user_id = ?",
                (session_id, user_id), write=True).rowcount > 0


def study_day_stats(path, user_id, study_date):
    row = _run(path, "SELECT COUNT(*) AS total, COALESCE(SUM(completed),0) AS done, "
               "COALESCE(SUM(duration),0) AS planned, "
               "COALESCE(SUM(CASE WHEN completed=1 THEN duration ELSE 0 END),0) AS minutes_done "
               "FROM study_sessions WHERE user_id = ? AND study_date = ?", (user_id, study_date), one=True)
    return dict(row)


# ---------- Analytics (all numbers come from the database) ----------
def analytics(path, user_id, categories, priorities):
    today = date.today()
    tasks = _run(path, "SELECT category, priority, status, deadline, created_date, completed_date "
                 "FROM tasks WHERE user_id = ?", (user_id,))
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    weekly = {"labels": [d.strftime("%a %d") for d in days],
              "completed": [sum(1 for t in tasks if t["completed_date"] == d.isoformat()) for d in days],
              "created": [sum(1 for t in tasks if (t["created_date"] or "")[:10] == d.isoformat()) for d in days]}
    months = []
    y, m = today.year, today.month
    for _ in range(6):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months.reverse()
    key = lambda y, m: f"{y}-{m:02d}"
    monthly = {"labels": [date(y, m, 1).strftime("%b %Y") for y, m in months],
               "created": [sum(1 for t in tasks if (t["created_date"] or "")[:7] == key(y, m)) for y, m in months],
               "completed": [sum(1 for t in tasks if (t["completed_date"] or "")[:7] == key(y, m)) for y, m in months]}
    total = len(tasks)
    done = [t for t in tasks if t["status"] == "Completed"]
    on_time = sum(1 for t in done if (t["completed_date"] or "9999") <= t["deadline"])
    study = _run(path, "SELECT study_date, SUM(duration) AS mins FROM study_sessions "
                 "WHERE user_id = ? AND completed = 1 GROUP BY study_date", (user_id,))
    mins = {r["study_date"]: r["mins"] for r in study}
    return {"weekly": weekly, "monthly": monthly,
            "category": {"labels": categories, "values": [sum(1 for t in tasks if t["category"] == c) for c in categories]},
            "priority": {"labels": priorities, "values": [sum(1 for t in tasks if t["priority"] == p) for p in priorities]},
            "study": {"labels": weekly["labels"], "values": [mins.get(d.isoformat(), 0) for d in days]},
            "summary": {"total": total, "completed": len(done),
                        "productivity": round(len(done) * 100 / total) if total else 0,
                        "on_time": round(on_time * 100 / len(done)) if done else 0,
                        "study_minutes": sum(mins.values())}}
