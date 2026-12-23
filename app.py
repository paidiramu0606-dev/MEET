import time
from dotenv import load_dotenv
load_dotenv()
import streamlit as st
import db, theme
from views import employee, home, login, manager, profile, register, sidebar

def page(fn, title, path, default=False):
    return st.Page(fn, title=title, url_path=path, default=default)

def main():
    st.set_page_config(page_title="Meeting to Action", page_icon="✅", layout="wide")
    db.init()
    theme.apply()
    ss = st.session_state
    # the token is kept in the address so a refresh stays logged in
    token = st.query_params.get("s") or ss.get("token")
    user = db.session_user(token, time.time()) if token else None
    ss.user = user

    if not user:
        ss.pages = {"home": page(home.show, "Home", "home", True),
                    "login": page(login.show, "Log in", "login"),
                    "register": page(register.show, "Create account", "register")}
        pages = list(ss.pages.values())
    elif user["role"] == "manager":
        pages = [page(manager.overview, "Dashboard", "dashboard", True),
                 page(manager.new_meeting, "New meeting", "meeting"),
                 page(manager.history, "History", "history"),
                 page(manager.team, "Team", "team"),
                 page(profile.show, "My profile", "profile")]
    else:
        pages = [page(employee.show, "My tasks", "tasks", True),
                 page(profile.show, "My profile", "profile")]

    current = st.navigation(pages)
    if user:
        ss.token = token
        st.query_params["s"] = token
    current.run()
    if user:  # drawn after the page so the numbers include this run's changes
        sidebar.show(user)
        if st.sidebar.button("Log out", use_container_width=True):
            db.end_session(token)
            st.query_params.clear()
            ss.clear()
            st.rerun()

app = st.App(main)

if __name__ == "__main__":
    app.run()
