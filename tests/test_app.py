import os, sys, tempfile, time, unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")  # never touches app.db
sys.path.insert(0, ROOT)
import db
from streamlit.testing.v1 import AppTest

def page(module, fn, user=None):
    app = AppTest.from_string(
        f"import sys\nsys.path.insert(0, {ROOT!r})\nfrom views import {module}\n{module}.{fn}()",
        default_timeout=30)
    if user:
        app.session_state.user = user
    return app.run()

class AppTests(unittest.TestCase):
    def setUp(self):
        db.init()
        for table in ("users", "tasks", "sessions", "meetings"):
            db.run(f"DELETE FROM {table}")
        db.add_user("Ravi", "ravi@example.com", "password123")
        self.user = db.login("ravi@example.com", "password123", time.time())

    def test_overdue(self):
        task = {"deadline": "2026-01-01", "status": "Pending"}
        self.assertTrue(db.is_overdue(task, date(2026, 1, 2)))
        self.assertFalse(db.is_overdue(task, date(2026, 1, 1)))
        self.assertFalse(db.is_overdue({**task, "status": "Done"}, date(2026, 1, 2)))
        self.assertFalse(db.is_overdue({**task, "deadline": "Friday"}))

    def test_password_reset(self):
        temp = db.reset_password(self.user["id"])
        self.assertIsNone(db.login("ravi@example.com", "password123", time.time()))
        self.assertIsNotNone(db.login("ravi@example.com", temp, time.time()))

    def test_add_task_then_screens_load(self):
        app = page("manager", "overview")
        next(t for t in app.text_input if t.label == "Task title").input("Login page")
        next(b for b in app.button if b.label == "Add task").click()
        app.run()
        self.assertEqual(db.run("SELECT title FROM tasks")[0]["title"], "Login page")
        for module, fn in [("manager", "overview"), ("manager", "team"), ("manager", "history"),
                           ("employee", "show")]:
            self.assertFalse(page(module, fn, self.user).exception, (module, fn))

    def test_approval_screen(self):
        app = AppTest.from_string(
            f"import sys\nsys.path.insert(0, {ROOT!r})\nfrom views import meeting\nmeeting.meeting_tab(['Ravi'])",
            default_timeout=30)
        app.session_state.result = {"tasks": [{"title": "Demo", "owner": "Ravi", "deadline": "2030-01-04",
                                               "quote": "hi"}], "updates": []}
        app.session_state.source, app.session_state.held = "hi", date(2030, 1, 1)
        app.run()
        next(b for b in app.button if b.label == "Approve and save").click()
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(db.run("SELECT deadline FROM tasks")[0]["deadline"], "2030-01-04")

if __name__ == "__main__":
    unittest.main()
