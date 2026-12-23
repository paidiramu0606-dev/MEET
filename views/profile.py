import time
import streamlit as st
import db, theme
from views.meeting import STATUSES

def show():
    uid = st.session_state.user["id"]
    u = db.run("SELECT name,email,role,job,phone FROM users WHERE id=?", (uid,))[0]
    role = "Manager" if u["role"] == "manager" else "Employee"
    theme.hero(u["name"], f"{role} · {u['email']}")
    if u["role"] == "member":
        tasks = db.run("SELECT status FROM tasks WHERE owner=?", (u["name"],))
        for col, s in zip(st.columns(len(STATUSES)), STATUSES):
            col.metric(s, sum(t["status"] == s for t in tasks))
    with st.form("details"):
        job = st.text_input("Job title", u["job"] or "", max_chars=60)
        phone = st.text_input("Phone", u["phone"] or "", max_chars=20)
        if st.form_submit_button("Save profile"):
            db.run("UPDATE users SET job=?, phone=? WHERE id=?", (job.strip(), phone.strip(), uid))
            st.success("Profile saved.")
    with st.form("password", clear_on_submit=True):
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password (8+ characters)", type="password")
        again = st.text_input("Confirm new password", type="password")
        if st.form_submit_button("Change password"):
            if len(new) < 8 or new != again:
                st.error("New passwords must match and have 8+ characters.")
            elif db.change_password(uid, old, new, st.session_state.token, time.time()):
                st.success("Password changed.")
            else:
                st.error("Current password is wrong, or the account is locked for 5 minutes.")
