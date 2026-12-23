import time
import streamlit as st
import db, theme

def show():
    theme.hero("Welcome back", "Log in to see your dashboard.")
    with st.form("login"):
        email = st.text_input("Email")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Log in", type="primary"):
            user = db.login(email, pw, time.time())
            if user:
                st.session_state.token = db.start_session(user["id"], time.time())
                st.rerun()
            st.error("Email or password is wrong. After 5 wrong tries, the account locks for 5 minutes.")
