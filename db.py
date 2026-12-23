import hashlib, hmac, os, secrets, sqlite3
from datetime import date

DB = os.getenv("DB_PATH") or ("/tmp/app.db" if os.getenv("VERCEL") else "app.db")

def run(sql, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    with con:
        rows = [dict(r) for r in con.execute(sql, args).fetchall()]
    con.close()
    return rows

def is_overdue(task, today=None):
    try:
        due = date.fromisoformat(task["deadline"].strip())
    except (ValueError, AttributeError):
        return False  # "Friday", "Not assigned" and other free text
    return task["status"] != "Done" and due < (today or date.today())

def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000)

def add_user(name, email, pw, role="member"):
    salt = os.urandom(16)
    run("INSERT INTO users(name,email,salt,hash,role) VALUES(?,?,?,?,?)",
        (name.strip(), email.strip().lower(), salt, _hash(pw, salt), role))

def init():
    run("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
        email TEXT UNIQUE, salt BLOB, hash BLOB, role TEXT, fails INTEGER DEFAULT 0,
        locked_until REAL DEFAULT 0)""")
    run("""CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT, owner TEXT,
        deadline TEXT, status TEXT DEFAULT 'Pending', quote TEXT)""")
    run("CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, expires REAL)")
    if "note" not in [c["name"] for c in run("PRAGMA table_info(tasks)")]:
        run("ALTER TABLE tasks ADD COLUMN note TEXT DEFAULT ''")  # upgrades an existing app.db
    have = [c["name"] for c in run("PRAGMA table_info(users)")]
    for col in ("job", "phone"):
        if col not in have:
            run(f"ALTER TABLE users ADD COLUMN {col} TEXT DEFAULT ''")
    run("""CREATE TABLE IF NOT EXISTS meetings(id INTEGER PRIMARY KEY, held TEXT,
        summary TEXT, summary_te TEXT)""")
    email, pw = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if email and pw and not run("SELECT 1 FROM users WHERE role='manager'"):
        add_user("Manager", email, pw, "manager")

def login(email, pw, now):
    found = run("SELECT * FROM users WHERE email=?", (email.strip().lower(),))
    if not found or found[0]["locked_until"] > now:
        return None
    u = found[0]
    if hmac.compare_digest(u["hash"], _hash(pw, u["salt"])):
        run("UPDATE users SET fails=0 WHERE id=?", (u["id"],))
        return {"id": u["id"], "name": u["name"], "role": u["role"]}
    fails = u["fails"] + 1
    run("UPDATE users SET fails=?, locked_until=? WHERE id=?",
        (fails % 5, now + 300 if fails >= 5 else 0, u["id"]))
    return None

def change_password(user_id, old, new, token, now):
    email = run("SELECT email FROM users WHERE id=?", (user_id,))[0]["email"]
    if not login(email, old, now):  # wrong tries count towards the lockout
        return False
    salt = os.urandom(16)
    run("UPDATE users SET salt=?, hash=? WHERE id=?", (salt, _hash(new, salt), user_id))
    run("DELETE FROM sessions WHERE user_id=? AND token!=?", (user_id, _digest(token)))
    return True

def reset_password(user_id):
    """Sets a temporary password for a member, unlocks the account and signs them out."""
    temp, salt = secrets.token_urlsafe(9), os.urandom(16)
    run("UPDATE users SET salt=?, hash=?, fails=0, locked_until=0 WHERE id=? AND role='member'",
        (salt, _hash(temp, salt), user_id))
    run("DELETE FROM sessions WHERE user_id=?", (user_id,))
    return temp

def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def start_session(user_id, now):
    token = secrets.token_urlsafe(32)
    run("DELETE FROM sessions WHERE expires<?", (now,))
    run("INSERT INTO sessions VALUES(?,?,?)", (_digest(token), user_id, now + 3600))
    return token

def session_user(token, now):
    found = run("""SELECT u.id, u.name, u.role FROM sessions s JOIN users u ON u.id=s.user_id
        WHERE s.token=? AND s.expires>?""", (_digest(token), now))
    return found[0] if found else None

def end_session(token):
    run("DELETE FROM sessions WHERE token=?", (_digest(token),))
