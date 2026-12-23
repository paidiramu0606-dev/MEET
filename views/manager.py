import csv, io
from datetime import date
import pandas as pd
import streamlit as st
import db, theme
from views import calendar_view, meeting

def names():
    return [u["name"] for u in db.run("SELECT name FROM users WHERE role='member'")]

def overview():
    theme.hero("Manager dashboard", "See what is moving and what is stuck.")
    tasks = db.run("SELECT title,owner,deadline,status,note FROM tasks")
    colors = theme.STATUS_COLORS
    theme.tiles([("📋 All tasks", len(tasks), "#6D28D9")]
                + [(x, sum(t["status"] == x for t in tasks), colors[x]) for x in meeting.STATUSES]
                + [("Overdue", sum(map(db.is_overdue, tasks)), colors["Overdue"])])
    if tasks:
        done = sum(t["status"] == "Done" for t in tasks)
        st.progress(done / len(tasks), text=f"Team progress: {done / len(tasks):.0%} completed")
    insights, table, month, manage = st.tabs(["📊 Overview", "📋 Tasks", "📅 Calendar", "✏️ Manage"])
    with insights:
        charts(tasks)
    with table:
        task_table(tasks)
    with month:
        calendar_view.show(tasks)
    with manage:
        add_task()
        assign()
        delete()

def charts(tasks):
    if not tasks:
        return st.info("No tasks yet. Add one under Manage, or open New meeting.")
    left, right = st.columns(2)
    with left:
        st.subheader("🚨 Needs attention")
        stuck = [t for t in tasks if t["status"] != "Done" and
                 (db.is_overdue(t) or t["status"] == "Delayed" or t["owner"] == "Not assigned")]
        for t in stuck[:6]:
            why = "Overdue" if db.is_overdue(t) else "Delayed" if t["status"] == "Delayed" else "No owner"
            theme.card(t["title"], f"{t['owner']} · due {t['deadline']}" +
                       (f" · {t['note']}" if t["note"] else ""), theme.STATUS_COLORS["Delayed"], why)
        if len(stuck) > 6:
            st.caption(f"+ {len(stuck) - 6} more in the Tasks tab")
        if not stuck:
            st.success("Nothing is stuck. 🎉")
    with right:
        st.subheader("👥 Team workload")
        data = pd.DataFrame([{"Person": o, **{x: sum(t["owner"] == o and t["status"] == x for t in tasks)
                              for x in meeting.STATUSES}} for o in sorted({t["owner"] for t in tasks})])
        st.bar_chart(data, x="Person", y=meeting.STATUSES, horizontal=True, x_label="", y_label="",
                     color=[theme.STATUS_COLORS[x] for x in meeting.STATUSES])

def task_table(tasks):
    if not tasks:
        return st.info("No tasks yet.")
    a, b, c = st.columns([3, 2, 2])
    search = a.text_input("Search tasks").strip().lower()
    owner = b.selectbox("Filter by owner", ["All"] + sorted({t["owner"] for t in tasks}))
    status = c.selectbox("Filter by status", ["All", "Overdue"] + meeting.STATUSES)
    shown = [{**t, "overdue": "Yes" if db.is_overdue(t) else ""} for t in tasks
             if search in t["title"].lower() and owner in ("All", t["owner"])
             and (status in ("All", t["status"]) or status == "Overdue" and db.is_overdue(t))]
    if shown:
        st.dataframe(shown)
    else:
        st.info("No tasks match these filters.")
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(tasks[0]) + ["overdue"])
    w.writeheader()
    w.writerows({k: meeting.safe(v) for k, v in t.items()} for t in shown)
    a, b = st.columns(2)
    a.download_button("Download CSV", buf.getvalue(), "tasks.csv")
    if b.button("Send reminders"):
        try:
            meeting.send_reminders()
        except Exception:
            st.error("Email failed. Check the Gmail app password.")

def new_meeting():
    theme.hero("New meeting", "Upload or paste, review, then approve.")
    meeting.meeting_tab(names())

def team():
    theme.hero("Your team", "Employees appear here after they create an account.")
    people = db.run("SELECT id,name,email,job,phone FROM users WHERE role='member'")
    for p in people:
        theme.card(p["name"], " · ".join(filter(None, [p["job"], p["email"], p["phone"]])))
        tasks = db.run("SELECT title,deadline,status,note FROM tasks WHERE owner=?", (p["name"],))
        done = sum(t["status"] == "Done" for t in tasks)
        late = sum(map(db.is_overdue, tasks))
        with st.expander(f"{p['name']}: {done} of {len(tasks)} done, {late} overdue"):
            if tasks:
                st.dataframe(tasks)
            else:
                st.write("No tasks yet.")
            sure = st.checkbox("They forgot their password", key=f"forgot{p['id']}")
            if st.button("Create temporary password", key=f"reset{p['id']}", disabled=not sure):
                st.code(db.reset_password(p["id"]))
                st.warning("Shown only once. Share it privately and ask them to change it in My profile.")
    if not people:
        st.info("Share the team sign-up code with your employees.")

def add_task():
    with st.expander("➕ Add a task"), st.form("add", clear_on_submit=True):
        title = st.text_input("Task title", max_chars=200)
        owner = st.selectbox("Assign to", ["Not assigned"] + names())
        due = st.date_input("Due date 📆", None, format="DD/MM/YYYY")
        if st.form_submit_button("Add task"):
            if not title.strip():
                st.error("Enter a task title.")
            else:
                db.run("INSERT INTO tasks(title,owner,deadline,quote) VALUES(?,?,?,'')",
                       (title.strip(), owner, due.isoformat() if due else "Not assigned"))
                st.rerun()

def assign():
    st.subheader("Update tasks")
    people = ["Not assigned"] + names()
    done_too = st.checkbox("Show completed tasks (to reopen one)")
    for t in db.run("SELECT * FROM tasks WHERE status!='Done' OR ?", (done_too,)):
        a, b, s, c = st.columns([3, 2, 2, 2])
        a.write(t["title"])
        owner = b.selectbox("Owner", people,
            people.index(t["owner"]) if t["owner"] in people else 0, key=f"own{t['id']}_{t['owner']}")
        status = s.selectbox("Status", meeting.STATUSES, meeting.STATUSES.index(t["status"]),
            key=f"st{t['id']}_{t['status']}")
        try:
            old = date.fromisoformat(t["deadline"].strip())
        except (ValueError, AttributeError):
            old = None  # "Friday", "Not assigned" and other free text
        picked = c.date_input("Deadline 📆", old, format="DD/MM/YYYY", key=f"due{t['id']}_{t['deadline']}")
        if old is None and t["deadline"] not in (None, "", "Not assigned"):
            c.caption(f"Currently: {t['deadline']}")
        due = t["deadline"]  # keep the stored text unless the date was changed
        if picked != old:
            due = picked.isoformat() if picked else "Not assigned"
        if (owner, due, status) != (t["owner"], t["deadline"], t["status"]):
            db.run("UPDATE tasks SET owner=?, deadline=?, status=? WHERE id=?", (owner, due, status, t["id"]))
            st.rerun()

def delete():
    with st.expander("Delete a task"):
        rows = {t["id"]: t for t in db.run("SELECT id,title,owner FROM tasks")}
        pick = st.selectbox("Task to delete", list(rows), index=None,
            format_func=lambda i: f"{rows[i]['title']} ({rows[i]['owner']})")
        sure = st.checkbox("I understand this can't be undone", key=f"sure{pick}")
        if st.button("Delete task", disabled=not (pick and sure)):
            db.run("DELETE FROM tasks WHERE id=?", (pick,))
            st.rerun()

def history():
    theme.hero("Meeting history", "Summaries of approved meetings.")
    rows = db.run("SELECT * FROM meetings ORDER BY held DESC, id DESC")
    if not rows:
        return st.info("Approved meetings will appear here.")
    lang = st.radio("Summary language", ["English", "Telugu"], horizontal=True)
    for r in rows:
        with st.expander(f"Meeting on {r['held']}"):
            st.text(r["summary_te" if lang == "Telugu" else "summary"])
