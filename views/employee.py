import streamlit as st
import db, theme
from views.meeting import STATUSES

def show():
    name = st.session_state.user["name"]
    theme.hero(f"Hi {name}", "Here is what you've taken on.")
    tasks = db.run("SELECT * FROM tasks WHERE owner=?", (name,))
    if not tasks:
        return st.info("No tasks assigned to you yet.")
    done = sum(t["status"] == "Done" for t in tasks)
    st.progress(done / len(tasks), text=f"{done} of {len(tasks)} done")
    for t in tasks:
        a, b = st.columns([3, 1])
        with a:
            late = db.is_overdue(t)
            theme.card(t["title"], f"Due: {t['deadline']}", theme.STATUS_COLORS["Overdue" if late else t["status"]],
                       "Overdue" if late else t["status"])
            note = st.text_input("Note for manager (e.g. why it's delayed)", t["note"] or "",
                                 key=f"n{t['id']}_{t['note']}", max_chars=300)
        s = b.selectbox("Status", STATUSES, STATUSES.index(t["status"]), key=f"s{t['id']}_{t['status']}")
        if s != t["status"]:
            db.run("UPDATE tasks SET status=? WHERE id=? AND owner=?", (s, t["id"], name))
            st.rerun()
        if note != (t["note"] or ""):
            db.run("UPDATE tasks SET note=? WHERE id=? AND owner=?", (note, t["id"], name))
            st.rerun()
