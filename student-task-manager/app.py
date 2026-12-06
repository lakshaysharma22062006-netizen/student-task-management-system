"""Student Productivity Management System - Flask application."""
import os
import re
import secrets
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import database as db
from icons import icon

CATEGORIES = ["Assignment", "Project", "Exam", "Practical", "Personal"]
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Pending", "In Progress", "Completed"]          # stored values
STATUS_LABELS = {"Pending": "To Do", "In Progress": "In Progress", "Completed": "Completed"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
QUOTES = [
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("Small daily improvements are the key to staggering long-term results.", "Robin Sharma"),
    ("Don't watch the clock; do what it does. Keep going.", "Sam Levenson"),
    ("The future depends on what you do today.", "Mahatma Gandhi"),
    ("Success is the sum of small efforts repeated day in and day out.", "Robert Collier"),
    ("Focus on being productive instead of busy.", "Tim Ferriss"),
    ("You don't have to be great to start, but you have to start to be great.", "Zig Ziglar"),
    ("Well begun is half done.", "Aristotle"),
    ("Discipline is the bridge between goals and accomplishment.", "Jim Rohn"),
    ("Education is the passport to the future.", "Malcolm X"),
    ("Push yourself, because no one else is going to do it for you.", "Unknown"),
]


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    app.config["DATABASE"] = db_path or os.environ.get("DATABASE_PATH", "tasks.db")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    db.init_db(app.config["DATABASE"])          # creates tables / upgrades old databases
    app.jinja_env.globals["icon"] = icon

    def dbp():
        return app.config["DATABASE"]

    def uid():
        return session["user_id"]

    def wants_json():
        return request.headers.get("X-Requested-With") == "fetch"

    def parse_date(value, default=None):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
        except (ValueError, TypeError):
            return default

    # ---------- helpers ----------
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                if wants_json():
                    return jsonify(error="Please log in."), 401
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    def validate_task(form):
        """Returns (cleaned_data, error_message)."""
        data = dict(title=form.get("title", "").strip(),
                    description=form.get("description", "").strip(),
                    category=form.get("category", ""), priority=form.get("priority", ""),
                    deadline=form.get("deadline", ""),
                    start_date=form.get("start_date", "").strip(),
                    status=form.get("status", "Pending") or "Pending")
        if not data["title"]:
            return data, "Task title is required."
        if len(data["title"]) > 100:
            return data, "Title must be 100 characters or less."
        if len(data["description"]) > 500:
            return data, "Description must be 500 characters or less."
        if data["category"] not in CATEGORIES:
            return data, "Please choose a valid category."
        if data["priority"] not in PRIORITIES:
            return data, "Please choose a valid priority."
        if data["status"] not in STATUSES:
            return data, "Please choose a valid status."
        if not parse_date(data["deadline"]):
            return data, "Please enter a valid deadline date."
        if data["start_date"]:
            if not parse_date(data["start_date"]):
                return data, "Please enter a valid start date."
            if data["start_date"] > data["deadline"]:
                return data, "Start date cannot be after the deadline."
        return data, None

    def change_status(task, status):
        """Move a task to a new status + write activity / notification."""
        if status not in STATUSES or task["status"] == status:
            return
        db.set_status(dbp(), uid(), task["id"], status)
        if status == "Completed":
            db.log_activity(dbp(), uid(), "completed", f"Completed “{task['title']}”")
            db.add_notification(dbp(), uid(), f"Great job! You completed “{task['title']}”.", "success")
        else:
            db.log_activity(dbp(), uid(), "moved", f"Moved “{task['title']}” to {STATUS_LABELS[status]}")

    # ---------- CSRF protection (skipped only in unit tests) ----------
    @app.before_request
    def csrf_protect():
        if request.method == "POST" and not app.config.get("TESTING"):
            token = session.get("csrf_token")
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
            if not token or token != sent:
                abort(400, "Invalid or missing security token. Please reload the page.")

    @app.context_processor
    def inject_globals():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        ctx = dict(csrf_token=session["csrf_token"], today=date.today().isoformat(),
                   categories=CATEGORIES, priorities=PRIORITIES, statuses=STATUSES,
                   status_labels=STATUS_LABELS, user_name=session.get("user_name"),
                   theme=None, notif_count=0, endpoint=request.endpoint)
        if "user_id" in session:
            user = db.get_user(dbp(), uid())
            if user is None:                      # account vanished: log out safely
                session.clear()
            else:
                ctx["theme"] = user["theme"] or "light"
                ctx["notif_count"] = db.notification_count(dbp(), uid())
        return ctx

    # ---------- public pages ----------
    @app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            error = None
            if len(name) < 2:
                error = "Name must be at least 2 characters."
            elif not EMAIL_RE.match(email):
                error = "Please enter a valid email address."
            elif len(password) < 6:
                error = "Password must be at least 6 characters."
            elif password != confirm:
                error = "Passwords do not match."
            if not error:
                new_id = db.create_user(dbp(), name, email, generate_password_hash(password))
                if new_id is None:
                    error = "This email is already registered. Try logging in."
                else:
                    flash("Registration successful! Please log in.", "success")
                    return redirect(url_for("login"))
            flash(error, "error")
            return render_template("register.html", name=name, email=email), 400
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = db.get_user_by_email(dbp(), email)
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                return redirect(url_for("dashboard"))
            flash("Invalid email or password.", "error")
            return render_template("login.html", email=email), 401
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    # ---------- dashboard ----------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        user = db.get_user(dbp(), uid())
        today = date.today()
        quote = QUOTES[today.timetuple().tm_yday % len(QUOTES)]
        hour = datetime.now().hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        return render_template(
            "dashboard.html", stats=db.get_dashboard_stats(dbp(), uid()),
            upcoming=db.get_upcoming(dbp(), uid()), activities=db.recent_activities(dbp(), uid()),
            recent=db.recent_tasks(dbp(), uid()), quote=quote, greeting=greeting, user=user,
            study=db.study_day_stats(dbp(), uid(), today.isoformat()))

    # ---------- tasks ----------
    @app.route("/tasks")
    @login_required
    def tasks():
        f = {k: request.args.get(k, "").strip() for k in
             ("q", "category", "priority", "status", "due", "sort", "order")}
        f["sort"] = f["sort"] or "deadline"
        f["order"] = f["order"] or "asc"
        rows = db.list_tasks(dbp(), uid(), f["q"], f["category"], f["priority"], f["status"],
                             f["sort"], f["order"], f["due"])
        return render_template("tasks.html", tasks=rows, filters=f)

    @app.route("/tasks/add", methods=["GET", "POST"])
    @login_required
    def add_task():
        if request.method == "POST":
            data, error = validate_task(request.form)
            if error:
                flash(error, "error")
                return render_template("add_task.html", task=data), 400
            db.add_task(dbp(), uid(), **data)
            db.log_activity(dbp(), uid(), "created", f"Created task “{data['title']}”")
            if data["status"] == "Completed":
                db.add_notification(dbp(), uid(), f"Great job! You completed “{data['title']}”.")
            flash("Task added successfully!", "success")
            return redirect(url_for("dashboard"))
        return render_template("add_task.html",
                               task={"deadline": parse_date(request.args.get("deadline"), date.today().isoformat())})

    @app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_task(task_id):
        task = db.get_task(dbp(), uid(), task_id)
        if task is None:
            abort(404)
        if request.method == "POST":
            data, error = validate_task(request.form)
            if error:
                flash(error, "error")
                data["id"] = task_id
                return render_template("edit_task.html", task=data), 400
            db.update_task(dbp(), uid(), task_id, **data)
            db.log_activity(dbp(), uid(), "updated", f"Updated task “{data['title']}”")
            change_status(task, data["status"])
            flash("Task updated successfully!", "success")
            return redirect(url_for("tasks"))
        return render_template("edit_task.html", task=task)

    @app.route("/tasks/<int:task_id>/delete", methods=["POST"])
    @login_required
    def delete_task(task_id):
        task = db.get_task(dbp(), uid(), task_id)
        if task is None or not db.delete_task(dbp(), uid(), task_id):
            abort(404)
        db.log_activity(dbp(), uid(), "deleted", f"Deleted task “{task['title']}”")
        flash("Task deleted.", "success")
        return redirect(request.referrer or url_for("tasks"))

    @app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
    @login_required
    def toggle_task(task_id):
        task = db.get_task(dbp(), uid(), task_id)
        if task is None:
            abort(404)
        change_status(task, "Pending" if task["status"] == "Completed" else "Completed")
        return redirect(request.referrer or url_for("tasks"))

    @app.route("/tasks/<int:task_id>/status", methods=["POST"])
    @login_required
    def task_status(task_id):
        """Used by the Kanban board (drag & drop and the move buttons)."""
        task = db.get_task(dbp(), uid(), task_id)
        if task is None:
            return (jsonify(error="Task not found."), 404) if wants_json() else abort(404)
        status = request.form.get("status", "")
        if status not in STATUSES:
            return (jsonify(error="Invalid status."), 400) if wants_json() else abort(400, "Invalid status.")
        change_status(task, status)
        if wants_json():
            return jsonify(ok=True, status=status)
        return redirect(request.referrer or url_for("kanban"))

    @app.route("/kanban")
    @login_required
    def kanban():
        rows = db.list_tasks(dbp(), uid(), sort="priority")
        columns = {s: [t for t in rows if t["status"] == s] for s in STATUSES}
        return render_template("kanban.html", columns=columns)

    # ---------- calendar ----------
    @app.route("/calendar")
    @login_required
    def calendar():
        return render_template("calendar.html")

    @app.route("/api/calendar")
    @login_required
    def api_calendar():
        tasks_, sessions_ = db.calendar_items(dbp(), uid())
        return jsonify(tasks=tasks_, sessions=sessions_)

    # ---------- study planner ----------
    @app.route("/planner")
    @login_required
    def planner():
        day = parse_date(request.args.get("date"), date.today().isoformat())
        d = date.fromisoformat(day)
        user = db.get_user(dbp(), uid())
        stats = db.study_day_stats(dbp(), uid(), day)
        goal = user["daily_goal"] or 120
        return render_template(
            "planner.html", day=day, prev_day=(d - timedelta(days=1)).isoformat(),
            next_day=(d + timedelta(days=1)).isoformat(), subjects=db.list_subjects(dbp(), uid()),
            sessions=db.list_sessions(dbp(), uid(), day), stats=stats, goal=goal,
            session_pct=round(stats["done"] * 100 / stats["total"]) if stats["total"] else 0,
            goal_pct=min(100, round(stats["minutes_done"] * 100 / goal)))

    @app.route("/planner/subjects/add", methods=["POST"])
    @login_required
    def add_subject():
        name = request.form.get("name", "").strip()
        color = request.form.get("color", "#6366f1")
        if not 2 <= len(name) <= 40:
            flash("Subject name must be 2 to 40 characters.", "error")
        elif not COLOR_RE.match(color):
            flash("Invalid colour.", "error")
        elif db.add_subject(dbp(), uid(), name, color) is None:
            flash("You already have a subject with that name.", "error")
        else:
            flash("Subject added.", "success")
        return redirect(url_for("planner", date=request.form.get("date", "")))

    @app.route("/planner/subjects/<int:subject_id>/delete", methods=["POST"])
    @login_required
    def delete_subject(subject_id):
        if not db.delete_subject(dbp(), uid(), subject_id):
            abort(404)
        flash("Subject and its study sessions deleted.", "success")
        return redirect(url_for("planner"))

    @app.route("/planner/sessions/add", methods=["POST"])
    @login_required
    def add_session():
        day = parse_date(request.form.get("study_date"))
        topic = request.form.get("topic", "").strip()
        subject = None
        try:
            subject = db.get_subject(dbp(), uid(), int(request.form.get("subject_id", "")))
            duration = int(request.form.get("duration", ""))
        except ValueError:
            duration = 0
        error = None
        if subject is None:
            error = "Please choose one of your subjects (add one first)."
        elif not day:
            error = "Please enter a valid study date."
        elif not 5 <= duration <= 600:
            error = "Duration must be between 5 and 600 minutes."
        elif len(topic) > 100:
            error = "Topic must be 100 characters or less."
        if error:
            flash(error, "error")
            return redirect(url_for("planner", date=day or ""))
        db.add_session(dbp(), uid(), subject["id"], topic, day, duration)
        db.log_activity(dbp(), uid(), "study", f"Planned {duration} min of {subject['name']}")
        flash("Study session added.", "success")
        return redirect(url_for("planner", date=day))

    @app.route("/planner/sessions/<int:session_id>/toggle", methods=["POST"])
    @login_required
    def toggle_session(session_id):
        item = db.get_session(dbp(), uid(), session_id)
        if item is None:
            abort(404)
        db.toggle_session(dbp(), uid(), session_id)
        if not item["completed"]:
            db.log_activity(dbp(), uid(), "study", f"Completed {item['duration']} min of {item['subject']}")
            db.add_notification(dbp(), uid(), f"Study session done: {item['subject']} ({item['duration']} min).")
        return redirect(url_for("planner", date=item["study_date"]))

    @app.route("/planner/sessions/<int:session_id>/delete", methods=["POST"])
    @login_required
    def delete_session(session_id):
        item = db.get_session(dbp(), uid(), session_id)
        if item is None:
            abort(404)
        db.delete_session(dbp(), uid(), session_id)
        flash("Study session deleted.", "success")
        return redirect(url_for("planner", date=item["study_date"]))

    # ---------- notifications ----------
    @app.route("/notifications")
    @login_required
    def notifications():
        soon = [t for t in db.get_upcoming(dbp(), uid(), 2)]
        return render_template("notifications.html", overdue=db.get_overdue(dbp(), uid()),
                               soon=soon, events=db.list_notifications(dbp(), uid()))

    @app.route("/notifications/read", methods=["POST"])
    @login_required
    def notifications_read():
        db.mark_notifications_read(dbp(), uid())
        return redirect(url_for("notifications"))

    @app.route("/notifications/clear", methods=["POST"])
    @login_required
    def notifications_clear():
        db.clear_notifications(dbp(), uid())
        flash("Notification history cleared.", "success")
        return redirect(url_for("notifications"))

    # ---------- analytics ----------
    @app.route("/analytics")
    @login_required
    def analytics():
        return render_template("analytics.html",
                               summary=db.analytics(dbp(), uid(), CATEGORIES, PRIORITIES)["summary"])

    @app.route("/api/analytics")
    @login_required
    def api_analytics():
        return jsonify(db.analytics(dbp(), uid(), CATEGORIES, PRIORITIES))

    # ---------- profile & settings ----------
    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = db.get_user(dbp(), uid())
        if request.method == "POST":
            action = request.form.get("action")
            if action == "name":
                name = request.form.get("name", "").strip()
                course = request.form.get("course", user["course"] or "").strip()
                college = request.form.get("college", user["college"] or "").strip()
                if len(name) < 2:
                    flash("Name must be at least 2 characters.", "error")
                elif len(course) > 80 or len(college) > 80:
                    flash("Course and college must be 80 characters or less.", "error")
                else:
                    db.update_user_details(dbp(), uid(), name, course, college)
                    session["user_name"] = name
                    flash("Profile updated.", "success")
            elif action == "password":
                old = request.form.get("old_password", "")
                new = request.form.get("new_password", "")
                if not check_password_hash(user["password_hash"], old):
                    flash("Current password is incorrect.", "error")
                elif len(new) < 6:
                    flash("New password must be at least 6 characters.", "error")
                else:
                    db.update_password(dbp(), uid(), generate_password_hash(new))
                    flash("Password changed.", "success")
            return redirect(url_for("profile"))
        return render_template("profile.html", user=user, stats=db.get_dashboard_stats(dbp(), uid()))

    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        user = db.get_user(dbp(), uid())
        if request.method == "POST":
            theme = request.form.get("theme", "light")
            try:
                goal = int(request.form.get("daily_goal", ""))
            except ValueError:
                goal = 0
            if theme not in ("light", "dark"):
                flash("Invalid theme.", "error")
            elif not 15 <= goal <= 960:
                flash("Daily study goal must be between 15 and 960 minutes.", "error")
            else:
                db.update_settings(dbp(), uid(), theme, goal, 1 if request.form.get("show_quotes") else 0)
                flash("Settings saved.", "success")
            return redirect(url_for("settings"))
        return render_template("settings.html", user=user)

    @app.route("/api/theme", methods=["POST"])
    @login_required
    def api_theme():
        theme = request.form.get("theme", "")
        if theme not in ("light", "dark"):
            return jsonify(error="Invalid theme."), 400
        db.update_theme(dbp(), uid(), theme)
        return jsonify(ok=True, theme=theme)

    # ---------- errors ----------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Page or item not found."), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, message=e.description), 400

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)),
            debug=os.environ.get("FLASK_DEBUG") == "1")
