from datetime import date
import streamlit as st
import db, theme

def upcoming(tasks, days=7):
    """Open tasks with a real date from today to `days` ahead, soonest first."""
    out = []
    for t in tasks:
        try:
            gap = (date.fromisoformat(t["deadline"]) - date.today()).days
        except (ValueError, TypeError):
            continue
        if t["status"] != "Done" and 0 <= gap <= days:
            out.append(t)
    return sorted(out, key=lambda t: t["deadline"])

def show(user):
    manager = user["role"] == "manager"
    with st.sidebar:
        theme.card(f"👤 {user['name']}", "Manager" if manager else "Employee")
        tasks = db.run("SELECT * FROM tasks" if manager else "SELECT * FROM tasks WHERE owner=?",
                       () if manager else (user["name"],))
        done = sum(t["status"] == "Done" for t in tasks)
        st.progress(done / len(tasks) if tasks else 0.0, text=f"✅ {done} of {len(tasks)} done")
        theme.tiles([("Open", len(tasks) - done, "#2563EB"),
                     ("Overdue", sum(map(db.is_overdue, tasks)), theme.STATUS_COLORS["Overdue"])])
        st.markdown("**⏰ Due in 7 days**")
        soon = upcoming(tasks)
        for t in soon[:4]:
            theme.card(t["title"], f"{date.fromisoformat(t['deadline']):%a %d %b}" +
                       (f" · {t['owner']}" if manager else ""), theme.STATUS_COLORS[t["status"]])
        if not soon:
            st.caption("Nothing due.")
