import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.fd, self.path = tempfile.mkstemp(suffix=".db")
        self.app = create_app(self.path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.fd)
        os.remove(self.path)

    def register(self, name="Asha", email="asha@test.com", pw="secret123"):
        return self.client.post("/register", data=dict(
            name=name, email=email, password=pw, confirm_password=pw))

    def login(self, email="asha@test.com", pw="secret123"):
        return self.client.post("/login", data=dict(email=email, password=pw))

    def task_data(self, **kw):
        d = dict(title="Finish report", description="Chapter 1", category="Assignment",
                 priority="High", deadline=date.today().isoformat())
        d.update(kw)
        return d

    def register_and_login(self, **kw):
        self.register(**kw)
        return self.login(kw.get("email", "asha@test.com"), kw.get("pw", "secret123"))


class AuthTests(BaseTest):
    def test_register_success(self):
        r = self.register()
        self.assertEqual(r.status_code, 302)

    def test_register_duplicate_email(self):
        self.register()
        r = self.register()
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"already registered", r.data)

    def test_register_validation(self):
        r = self.register(pw="123")
        self.assertEqual(r.status_code, 400)
        r = self.register(email="not-an-email")
        self.assertEqual(r.status_code, 400)

    def test_password_is_hashed(self):
        import database as db
        self.register()
        user = db.get_user_by_email(self.path, "asha@test.com")
        self.assertNotEqual(user["password_hash"], "secret123")

    def test_login_success_and_logout(self):
        self.register()
        r = self.login()
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.client.get("/logout")
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_login_wrong_password(self):
        self.register()
        self.assertEqual(self.login(pw="wrongpass").status_code, 401)

    def test_dashboard_requires_login(self):
        r = self.client.get("/dashboard")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])


class TaskTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.register_and_login()

    def test_add_task(self):
        r = self.client.post("/tasks/add", data=self.task_data())
        self.assertEqual(r.status_code, 302)
        self.assertIn(b"Finish report", self.client.get("/dashboard").data)

    def test_add_task_validation(self):
        self.assertEqual(self.client.post("/tasks/add", data=self.task_data(title="")).status_code, 400)
        self.assertEqual(self.client.post("/tasks/add", data=self.task_data(priority="Urgent")).status_code, 400)
        self.assertEqual(self.client.post("/tasks/add", data=self.task_data(deadline="abc")).status_code, 400)

    def test_edit_task(self):
        self.client.post("/tasks/add", data=self.task_data())
        r = self.client.post("/tasks/1/edit", data=self.task_data(title="Updated title"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(b"Updated title", self.client.get("/dashboard").data)

    def test_delete_task(self):
        self.client.post("/tasks/add", data=self.task_data())
        self.client.post("/tasks/1/delete")
        self.assertNotIn(b"Finish report", self.client.get("/tasks").data)

    def test_complete_task_and_stats(self):
        self.client.post("/tasks/add", data=self.task_data())
        self.client.post("/tasks/1/toggle")
        import database as db
        self.assertEqual(db.get_stats(self.path, 1),
                         {"total": 1, "pending": 0, "completed": 1})
        self.assertEqual(len(db.list_tasks(self.path, 1, status="Completed")), 1)

    def test_search_and_filter(self):
        self.client.post("/tasks/add", data=self.task_data(title="Math homework"))
        self.client.post("/tasks/add", data=self.task_data(title="Lab file", category="Practical", priority="Low"))
        import database as db
        self.assertEqual(len(db.list_tasks(self.path, 1, search="Math")), 1)
        self.assertEqual(len(db.list_tasks(self.path, 1, category="Practical")), 1)
        self.assertEqual(len(db.list_tasks(self.path, 1, priority="Low")), 1)

    def test_upcoming_deadlines(self):
        self.client.post("/tasks/add", data=self.task_data())
        import database as db
        self.assertEqual(len(db.get_upcoming(self.path, 1)), 1)

    def test_users_cannot_access_each_others_tasks(self):
        self.client.post("/tasks/add", data=self.task_data())
        self.client.get("/logout")
        self.register_and_login(name="Ravi", email="ravi@test.com")
        self.assertEqual(self.client.get("/tasks/1/edit").status_code, 404)
        self.assertEqual(self.client.post("/tasks/1/delete").status_code, 404)
        self.assertEqual(self.client.post("/tasks/1/toggle").status_code, 404)
        self.assertNotIn(b"Finish report", self.client.get("/dashboard").data)

    def test_profile(self):
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.client.post("/profile", data=dict(action="name", name="New Name"))
        self.assertIn(b"New Name", self.client.get("/profile").data)



class UpgradeTests(BaseTest):
    """Tests for the productivity-suite modules added in the upgrade."""

    def setUp(self):
        super().setUp()
        self.register_and_login()
        import database as db
        self.db = db

    def test_all_pages_load(self):
        for url in ["/dashboard", "/tasks", "/tasks/add", "/kanban", "/calendar", "/planner",
                    "/notifications", "/analytics", "/profile", "/settings",
                    "/api/calendar", "/api/analytics"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_dashboard_stats_overdue_and_percent(self):
        self.client.post("/tasks/add", data=self.task_data(deadline="2020-01-01"))
        self.client.post("/tasks/add", data=self.task_data(title="B"))
        self.client.post("/tasks/2/toggle")
        s = self.db.get_dashboard_stats(self.path, 1)
        self.assertEqual((s["total"], s["completed"], s["pending"], s["overdue"], s["percent"]),
                         (2, 1, 1, 1, 50))

    def test_kanban_status_change(self):
        self.client.post("/tasks/add", data=self.task_data())
        r = self.client.post("/tasks/1/status", data={"status": "In Progress"},
                             headers={"X-Requested-With": "fetch"})
        self.assertEqual(r.get_json()["status"], "In Progress")
        self.assertEqual(self.db.get_task(self.path, 1, 1)["status"], "In Progress")
        self.client.post("/tasks/1/status", data={"status": "Completed"})
        self.assertEqual(self.db.get_task(self.path, 1, 1)["status"], "Completed")
        self.assertIsNotNone(self.db.get_task(self.path, 1, 1)["completed_date"])
        bad = self.client.post("/tasks/1/status", data={"status": "Nope"},
                               headers={"X-Requested-With": "fetch"})
        self.assertEqual(bad.status_code, 400)
        self.assertIn(b"Finish report", self.client.get("/kanban").data)

    def test_start_date_validation_and_sorting(self):
        bad = self.client.post("/tasks/add", data=self.task_data(start_date="2999-01-01"))
        self.assertEqual(bad.status_code, 400)
        self.client.post("/tasks/add", data=self.task_data(title="Low one", priority="Low", deadline="2030-01-01"))
        self.client.post("/tasks/add", data=self.task_data(title="High one", priority="High", deadline="2030-06-01"))
        by_priority = self.db.list_tasks(self.path, 1, sort="priority")
        self.assertEqual(by_priority[0]["title"], "High one")
        by_deadline = self.db.list_tasks(self.path, 1, sort="deadline", order="desc")
        self.assertEqual(by_deadline[0]["title"], "High one")
        self.assertEqual(len(self.db.list_tasks(self.path, 1, due="overdue")), 0)

    def test_calendar_api_and_privacy(self):
        self.client.post("/tasks/add", data=self.task_data(category="Exam"))
        data = self.client.get("/api/calendar").get_json()
        self.assertEqual(data["tasks"][0]["category"], "Exam")
        self.client.get("/logout")
        self.register_and_login(name="Ravi", email="ravi@test.com")
        self.assertEqual(self.client.get("/api/calendar").get_json()["tasks"], [])

    def test_study_planner_flow(self):
        self.client.post("/planner/subjects/add", data={"name": "Maths", "color": "#112233"})
        dup = self.client.post("/planner/subjects/add", data={"name": "Maths", "color": "#112233"})
        self.assertEqual(dup.status_code, 302)
        self.assertEqual(len(self.db.list_subjects(self.path, 1)), 1)
        day = date.today().isoformat()
        self.client.post("/planner/sessions/add", data={"subject_id": 1, "topic": "Algebra",
                                                         "study_date": day, "duration": 60})
        self.client.post("/planner/sessions/add", data={"subject_id": 1, "study_date": day, "duration": 1})
        self.assertEqual(self.db.study_day_stats(self.path, 1, day)["total"], 1)  # invalid one rejected
        self.client.post("/planner/sessions/1/toggle")
        st = self.db.study_day_stats(self.path, 1, day)
        self.assertEqual((st["done"], st["minutes_done"], st["planned"]), (1, 60, 60))
        self.assertIn(b"Algebra", self.client.get("/planner").data)
        self.client.post("/planner/sessions/1/delete")
        self.assertEqual(self.db.study_day_stats(self.path, 1, day)["total"], 0)

    def test_planner_is_private(self):
        self.client.post("/planner/subjects/add", data={"name": "Maths", "color": "#112233"})
        self.client.post("/planner/sessions/add", data={"subject_id": 1, "study_date": date.today().isoformat(), "duration": 30})
        self.client.get("/logout")
        self.register_and_login(name="Ravi", email="ravi@test.com")
        self.assertEqual(self.client.post("/planner/sessions/1/toggle").status_code, 404)
        self.assertEqual(self.client.post("/planner/sessions/1/delete").status_code, 404)
        self.assertEqual(self.client.post("/planner/subjects/1/delete").status_code, 404)
        r = self.client.post("/planner/sessions/add", data={"subject_id": 1, "study_date": date.today().isoformat(), "duration": 30})
        self.assertEqual(self.db.study_day_stats(self.path, 2, date.today().isoformat())["total"], 0)

    def test_notifications(self):
        self.client.post("/tasks/add", data=self.task_data(title="Late one", deadline="2020-01-01"))
        self.client.post("/tasks/add", data=self.task_data(title="Soon one"))
        self.assertGreaterEqual(self.db.notification_count(self.path, 1), 2)
        page = self.client.get("/notifications").data
        self.assertIn(b"Late one", page)
        self.assertIn(b"overdue", page)
        self.client.post("/tasks/2/toggle")  # completing creates a notification
        self.assertIn(b"completed", self.client.get("/notifications").data)
        self.client.post("/notifications/read")
        self.assertEqual(len([n for n in self.db.list_notifications(self.path, 1) if not n["is_read"]]), 0)

    def test_analytics_api_uses_real_data(self):
        self.client.post("/tasks/add", data=self.task_data(category="Exam", priority="Low"))
        self.client.post("/tasks/1/toggle")
        d = self.client.get("/api/analytics").get_json()
        self.assertEqual(d["category"]["values"][d["category"]["labels"].index("Exam")], 1)
        self.assertEqual(d["priority"]["values"][d["priority"]["labels"].index("Low")], 1)
        self.assertEqual(sum(d["weekly"]["completed"]), 1)
        self.assertEqual(d["summary"]["productivity"], 100)

    def test_settings_theme_and_profile_details(self):
        self.client.post("/settings", data={"theme": "dark", "daily_goal": "90"})
        user = self.db.get_user(self.path, 1)
        self.assertEqual((user["theme"], user["daily_goal"], user["show_quotes"]), ("dark", 90, 0))
        self.assertIn(b'data-theme="dark"', self.client.get("/dashboard").data)
        self.assertNotIn(b"motivational", self.client.get("/dashboard").data.lower())
        self.client.post("/settings", data={"theme": "dark", "daily_goal": "5"})   # invalid goal
        self.assertEqual(self.db.get_user(self.path, 1)["daily_goal"], 90)
        self.assertEqual(self.client.post("/api/theme", data={"theme": "light"}).status_code, 200)
        self.assertEqual(self.client.post("/api/theme", data={"theme": "pink"}).status_code, 400)
        self.client.post("/profile", data={"action": "name", "name": "Asha K", "course": "BCA", "college": "XYZ"})
        self.assertEqual(self.db.get_user(self.path, 1)["course"], "BCA")

    def test_change_password(self):
        self.client.post("/profile", data={"action": "password", "old_password": "secret123", "new_password": "newpass99"})
        self.client.get("/logout")
        self.assertEqual(self.login(pw="secret123").status_code, 401)
        self.assertEqual(self.login(pw="newpass99").status_code, 302)

    def test_activity_history(self):
        self.client.post("/tasks/add", data=self.task_data())
        self.client.post("/tasks/1/edit", data=self.task_data(title="Renamed"))
        acts = [a["action"] for a in self.db.recent_activities(self.path, 1)]
        self.assertIn("created", acts)
        self.assertIn("updated", acts)

    def test_csrf_enforced_outside_testing(self):
        self.app.config["TESTING"] = False
        self.assertEqual(self.client.post("/tasks/add", data=self.task_data()).status_code, 400)


class MigrationTests(unittest.TestCase):
    """An old (version 1) database must keep its data after the upgrade."""

    def test_old_database_is_upgraded_without_data_loss(self):
        import sqlite3
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        conn = sqlite3.connect(path)
        conn.executescript("""
            CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT NOT NULL,
                description TEXT DEFAULT '', category TEXT NOT NULL, priority TEXT NOT NULL, deadline TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending', created_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        """)
        from werkzeug.security import generate_password_hash
        conn.execute("INSERT INTO users (name, email, password_hash) VALUES ('Old User', 'old@test.com', ?)",
                     (generate_password_hash("oldpass1"),))
        conn.execute("INSERT INTO tasks (user_id, title, category, priority, deadline, status) "
                     "VALUES (1, 'Old task', 'Exam', 'High', '2030-01-01', 'Completed')")
        conn.commit()
        conn.close()
        try:
            app = create_app(path)
            app.config["TESTING"] = True
            c = app.test_client()
            self.assertEqual(c.post("/login", data=dict(email="old@test.com", password="oldpass1")).status_code, 302)
            self.assertIn(b"Old task", c.get("/tasks").data)
            import database as db
            task = db.get_task(path, 1, 1)
            self.assertIsNotNone(task["completed_date"])      # back-filled for old completed tasks
            self.assertEqual(db.get_user(path, 1)["theme"], "light")
            self.assertEqual(c.get("/dashboard").status_code, 200)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
