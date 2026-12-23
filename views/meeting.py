import os, re, smtplib
from datetime import date
from email.message import EmailMessage
import streamlit as st
import ai, db

STATUSES = ["Pending", "In progress", "Done", "Delayed"]
ss = st.session_state

def proof(quote, transcript):
    ok = bool(quote) and quote in transcript
    st.caption(f"Proof: “{quote}”" if ok else "⚠️ No exact proof found. Check before approving.")

def send_reminders():
    sender, pw = os.getenv("SMTP_EMAIL"), os.getenv("SMTP_APP_PASSWORD")
    if not (sender and pw):
        return st.error("Set SMTP_EMAIL and SMTP_APP_PASSWORD in .env or deployment secrets.")
    sent = 0
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(sender, pw)
        for u in db.run("SELECT name,email FROM users WHERE role='member'"):
            mine = db.run("SELECT * FROM tasks WHERE owner=? AND status!='Done'", (u["name"],))
            if not mine:
                continue
            msg = EmailMessage()
            msg["Subject"], msg["From"], msg["To"] = "Your pending tasks", sender, u["email"]
            msg.set_content(f"Hi {u['name']},\n\n" + "\n".join(
                f"- {t['title']} (due: {t['deadline']}, {t['status']}{', OVERDUE' if db.is_overdue(t) else ''})" for t in mine))
            server.send_message(msg)
            sent += 1
    st.success(f"Sent {sent} reminder(s).")

def safe(v):  # stops spreadsheet formula injection
    v = str(v)
    return "'" + v if v.startswith(("=", "+", "-", "@")) else v

def meeting_tab(names):
    audio = st.file_uploader("Meeting audio (optional, under 15 MB)", type=["mp3", "wav", "m4a"], max_upload_size=15)
    consent = st.checkbox("Everyone agreed to be recorded and processed by AI")
    if audio and st.button("Transcribe audio", disabled=not consent):
        if audio.size > 15 * 1024 * 1024:
            st.error("Use a file under 15 MB.")
        else:
            try:
                mime = {"mp3": "audio/mp3", "wav": "audio/wav", "m4a": "audio/m4a"}[audio.name.rsplit(".", 1)[-1].lower()]
                ss.text = ai.transcribe(audio.getvalue(), mime)
            except Exception as e:
                st.error("Couldn't transcribe. " + ai.explain(e))
    text = st.text_area("Transcript (correct any mistakes)", key="text", height=220, max_chars=30000)
    held = st.date_input("Meeting date", date.today(), format="DD/MM/YYYY")
    if st.button("Analyze meeting", type="primary", disabled=not (consent and text.strip())):
        open_tasks = db.run("SELECT id,title,owner,deadline,status FROM tasks WHERE status!='Done'")
        try:
            with st.spinner("Reading the meeting"):
                result = ai.analyze(text, open_tasks, names, held)
                for k in list(ss):  # drop edits left over from the previous analysis
                    if re.fullmatch(r"[ktodu]\d+", str(k)):
                        del ss[k]
                ss.result, ss.source, ss.held = result, text, held
        except Exception as e:
            st.error("Couldn't analyze. " + ai.explain(e))
    r = ss.get("result")
    if not r:
        return
    lang = st.radio("Summary language", ["English", "Telugu"], horizontal=True)
    st.info(r.get("summary_te" if lang == "Telugu" else "summary", ""))
    with st.form("approve"):
        new, changes = [], []
        for i, t in enumerate(r.get("tasks", [])):
            a, b, c, d = st.columns([1, 4, 2, 2])
            keep = a.checkbox("Keep", True, key=f"k{i}")
            title = b.text_input("Task", t.get("title", ""), key=f"t{i}")
            opts = ["Not assigned"] + names
            owner = c.selectbox("Owner", opts, opts.index(t["owner"]) if t.get("owner") in opts else 0, key=f"o{i}")
            try:
                suggested = date.fromisoformat(str(t.get("deadline", "")).strip())
            except ValueError:
                suggested = None
            picked = d.date_input("Deadline 📆", suggested, format="DD/MM/YYYY", key=f"d{i}")
            due = picked.isoformat() if picked else "Not assigned"
            proof(t.get("quote"), ss.source)
            if keep and title.strip():
                new.append((title, owner, due, t.get("quote", "")))
        for i, u in enumerate(r.get("updates", [])):
            old = db.run("SELECT * FROM tasks WHERE id=?", (u.get("id"),))
            if old and u.get("status") in STATUSES:
                due = u.get("deadline")
                due = old[0]["deadline"] if due in (None, "", "Not assigned") else due
                if st.checkbox(f"Meeting Memory: “{old[0]['title']}” → {u['status']}, due {due}", True, key=f"u{i}"):
                    changes.append((u["status"], due, old[0]["id"]))
                proof(u.get("quote"), ss.source)
        if st.form_submit_button("Approve and save"):
            for row in new:
                db.run("INSERT INTO tasks(title,owner,deadline,quote) VALUES(?,?,?,?)", row)
            for row in changes:
                db.run("UPDATE tasks SET status=?, deadline=? WHERE id=?", row)
            db.run("INSERT INTO meetings(held,summary,summary_te) VALUES(?,?,?)",
                   (ss.held.isoformat(), r.get("summary", ""), r.get("summary_te", "")))
            del ss["result"]
            st.rerun()

