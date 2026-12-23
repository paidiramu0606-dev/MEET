import calendar, html
from datetime import date
import streamlit as st
import db, theme

def show(tasks):
    ss = st.session_state
    today = date.today()
    ss.setdefault("month", (today.year, today.month))
    y, m = ss.month
    a, b, c = st.columns([1, 3, 1])
    if a.button("◀ Previous"):
        ss.month = (y - 1, 12) if m == 1 else (y, m - 1)
        st.rerun()
    b.subheader(f"{calendar.month_name[m]} {y}")
    if c.button("Next ▶"):
        ss.month = (y + 1, 1) if m == 12 else (y, m + 1)
        st.rerun()
    rows = "<tr>" + "".join(f"<th>{d}</th>" for d in calendar.day_abbr) + "</tr>"
    for week in calendar.monthcalendar(y, m):
        rows += "<tr>"
        for day in week:
            if not day:
                rows += "<td style='background:transparent'></td>"
                continue
            iso = date(y, m, day).isoformat()
            chips = ""
            for t in tasks:
                if t["deadline"] == iso:
                    color = theme.STATUS_COLORS["Overdue" if db.is_overdue(t) else t["status"]]
                    label = html.escape(f"{t['title']} ({t['owner']})")
                    chips += f'<span style="background:{color}" title="{label}">{label}</span>'
            cls = ' class="today"' if date(y, m, day) == today else ""
            rows += f"<td{cls}><b>{day}</b>{chips}</td>"
        rows += "</tr>"
    st.markdown(f'<table class="cal">{rows}</table>', unsafe_allow_html=True)
