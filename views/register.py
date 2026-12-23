import hmac, os, sqlite3, time
import streamlit as st
import db, theme

def show():
    theme.hero("Create your account", "Ask your organisation for your sign-up code.")
    with st.form("register"):
        role = st.radio("I am a", ["Employee", "Manager"], horizontal=True)
        name, email = st.text_input("Full name (as used in meetings)"), st.text_input("Email")
        pw = st.text_input("Password (8+ characters)", type="password")
        again = st.text_input("Confirm password", type="password")
        code = st.text_input("Sign-up code", type="password")
        if st.form_submit_button("Create account", type="primary"):
            real = os.getenv("MANAGER_CODE" if role == "Manager" else "TEAM_CODE", "")
            if not real or not hmac.compare_digest(code.encode(), real.encode()):
                st.error("That sign-up code isn't valid.")
            elif not name.strip() or "@" not in email or len(pw) < 8 or pw != again:
                st.error("Enter your name, a valid email and matching passwords of 8+ characters.")
            else:
                try:
                    db.add_user(name, email, pw, "manager" if role == "Manager" else "member")
                    user = db.login(email, pw, time.time())
                    st.session_state.token = db.start_session(user["id"], time.time())
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That name or email is already registered. Try logging in.")
