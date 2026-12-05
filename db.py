"""SQLite storage: users (scrypt-hashed passwords, lockout), application tracker, score history."""
import hashlib, hmac, os, re, secrets, sqlite3, time

DB_PATH = os.getenv("RESUMEIQ_DB", "resumeiq_data.db")
MAX_FAILS, LOCK_SECS = 5, 15 * 60
STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected"]


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS app_users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
        pw_hash TEXT NOT NULL, fails INTEGER DEFAULT 0, locked_until REAL DEFAULT 0, created_at REAL);
    CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
        company TEXT, role TEXT, status TEXT DEFAULT 'Saved', match_pct INTEGER, jd_text TEXT, notes TEXT, created_at REAL);
    CREATE TABLE IF NOT EXISTS score_history(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
        ats_score INTEGER, match_pct INTEGER, created_at REAL);
    CREATE TABLE IF NOT EXISTS saved_resumes(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, role TEXT NOT NULL, resume_text TEXT NOT NULL, ats_score INTEGER, created_at REAL);
    CREATE INDEX IF NOT EXISTS ix_app_user ON applications(user_id);
    CREATE INDEX IF NOT EXISTS ix_score_user ON score_history(user_id);
    CREATE INDEX IF NOT EXISTS ix_saved_resumes_user ON saved_resumes(user_id);""")
    return c


def _hash(pw: str, salt: bytes = None) -> str:
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + h.hex()


def _check(pw: str, stored: str) -> bool:
    salt, h = stored.split("$")
    return hmac.compare_digest(_hash(pw, bytes.fromhex(salt)).split("$")[1], h)


def strong_password(pw: str) -> bool:
    return len(pw) >= 8 and re.search(r"[A-Za-z]", pw) and re.search(r"\d", pw)


def signup(email: str, pw: str):
    email = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return None, "Invalid email."
    if not strong_password(pw):
        return None, "Password needs 8+ characters with letters and numbers."
    try:
        with _conn() as c:
            cur = c.execute("INSERT INTO app_users(email,pw_hash,created_at) VALUES(?,?,?)", (email, _hash(pw), time.time()))
            return cur.lastrowid, ""
    except sqlite3.IntegrityError:
        return None, "Email already registered."


def login(email: str, pw: str):
    email = email.strip().lower()
    with _conn() as c:
        u = c.execute("SELECT * FROM app_users WHERE email=?", (email,)).fetchone()
        if not u:
            _hash(pw)  # keep timing similar
            return None, "Wrong email or password."
        if u["locked_until"] > time.time():
            return None, "Too many attempts. Try again in a few minutes."
        if _check(pw, u["pw_hash"]):
            c.execute("UPDATE app_users SET fails=0, locked_until=0 WHERE id=?", (u["id"],))
            return u["id"], ""
        fails = u["fails"] + 1
        c.execute("UPDATE app_users SET fails=?, locked_until=? WHERE id=?",
                  (0 if fails >= MAX_FAILS else fails, time.time() + LOCK_SECS if fails >= MAX_FAILS else 0, u["id"]))
        return None, "Wrong email or password."


def add_application(uid, company, role, match_pct, jd_text, status="Saved", notes=""):
    with _conn() as c:
        return c.execute("INSERT INTO applications(user_id,company,role,status,match_pct,jd_text,notes,created_at) VALUES(?,?,?,?,?,?,?,?)",
                         (uid, company[:120], role[:120], status, match_pct, jd_text[:8000], notes[:2000], time.time())).lastrowid


def list_applications(uid):
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM applications WHERE user_id=? ORDER BY created_at DESC", (uid,))]


def update_status(uid, app_id, status):
    if status in STATUSES:
        with _conn() as c:
            c.execute("UPDATE applications SET status=? WHERE id=? AND user_id=?", (status, app_id, uid))


def delete_application(uid, app_id):
    with _conn() as c:
        c.execute("DELETE FROM applications WHERE id=? AND user_id=?", (app_id, uid))


def add_score(uid, ats_score, match_pct):
    with _conn() as c:
        c.execute("INSERT INTO score_history(user_id,ats_score,match_pct,created_at) VALUES(?,?,?,?)", (uid, ats_score, match_pct, time.time()))


def score_history(uid):
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM score_history WHERE user_id=? ORDER BY created_at", (uid,))]


def delete_account(uid):
    with _conn() as c:
        c.execute("DELETE FROM app_users WHERE id=?", (uid,))


# ──────────────────────────────────────────────────────────────────────────────
# Saved Resumes
# ──────────────────────────────────────────────────────────────────────────────

def save_resume(uid, name, role, resume_text, ats_score):
    """Save a resume version for the user."""
    with _conn() as c:
        return c.execute(
            "INSERT INTO saved_resumes(user_id, name, role, resume_text, ats_score, created_at) VALUES(?,?,?,?,?,?)",
            (uid, name[:100], role[:100], resume_text, ats_score, time.time())
        ).lastrowid


def list_saved_resumes(uid):
    """List all saved resumes for a user."""
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM saved_resumes WHERE user_id=? ORDER BY created_at DESC", (uid,)
        )]


def get_saved_resume(uid, resume_id):
    """Get a specific saved resume."""
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM saved_resumes WHERE id=? AND user_id=?", (resume_id, uid)
        ).fetchone()
        return dict(row) if row else None


def rename_saved_resume(uid, resume_id, new_name):
    """Rename a saved resume."""
    with _conn() as c:
        c.execute(
            "UPDATE saved_resumes SET name=? WHERE id=? AND user_id=?",
            (new_name[:100], resume_id, uid)
        )


def delete_saved_resume(uid, resume_id):
    """Delete a saved resume."""
    with _conn() as c:
        c.execute("DELETE FROM saved_resumes WHERE id=? AND user_id=?", (resume_id, uid))
