import streamlit as st
import theme

def show():
    theme.hero("Meeting to Action", "Turn every meeting into clear tasks, and follow them until they're done.")
    for col, color, (title, text) in zip(st.columns(3), ["#2563EB", "#DB2777", "#D97706"], [
        ("Summarize", "Upload audio or paste a transcript in English or Telugu."),
        ("Assign", "Approve each task with its owner, deadline and proof."),
        ("Follow up", "The next meeting updates earlier tasks.")]):
        with col:
            theme.card(title, text, color)
    a, b = st.columns(2)
    if a.button("Log in", type="primary", use_container_width=True):
        st.switch_page(st.session_state.pages["login"])
    if b.button("Create account", use_container_width=True):
        st.switch_page(st.session_state.pages["register"])
