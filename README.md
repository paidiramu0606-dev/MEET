# Meeting to Action
Turns meetings into approved tasks and follows up on them (IGNITE 2026, Problem 10).

## Run
    pip install -r requirements.txt
    cp .env.example .env     # first time only: add your Gemini key, admin login and sign-up codes
    streamlit run app.py
Log in as the manager (ADMIN_EMAIL). Ravi and Priya create employee accounts with TEAM_CODE.
Then use samples/meeting1.txt and meeting2.txt.

## Features
- Audio or pasted transcript (English/Telugu), with summaries in both languages
- Manager approves every AI task, with proof quoted from the transcript
- Meeting Memory: later meetings update earlier tasks
- Dashboard: add, assign, reopen, delete, search, filter, overdue flags, calendar dates, CSV
- Employee view: status updates and delay notes
- Profiles, password change, password reset by manager
- Meeting history and email reminders
- Colourful manager dashboard: charts, needs-attention list, month calendar
- Sidebar with progress, overdue count and upcoming deadlines

## Files
    app.py        entry point and navigation
    ai.py         Gemini transcription and analysis
    db.py         SQLite storage, passwords, sessions
    theme.py      styling
    views/        one file per screen
    tests/        automated tests
    samples/      demo transcripts

## Test
    python -m unittest discover tests

## Security in this prototype
Salted password hashing, role-based screens, login lockout, parameterized SQL, secrets kept in .env,
human approval of AI output, CSV injection protection, audio not saved by the app.

## Before real company use
HTTPS, PostgreSQL, password reset, company sign-in, audit logs, data retention policy and a paid AI
plan with suitable data terms. Possible stack: React, FastAPI, PostgreSQL, Docker.

## 2-minute demo
1. Problem (15 s): decisions get forgotten after meetings.
2. Meeting 1 (40 s): analyze, show proof, assign, approve.
3. Member login (20 s): Ravi sees only his tasks.
4. Meeting 2 (30 s): Meeting Memory updates the old task.
5. Close (15 s): reminders, one limitation (no voice-based speaker identification), next steps.
