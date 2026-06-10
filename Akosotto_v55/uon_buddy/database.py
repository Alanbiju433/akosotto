"""
Akosotto - Database layer
CSY2088 Group Project (AI) | 2025-26
Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath · Mohammed Badru Zhaman · Muhammad Huzaifa Shafique
"""
import sqlite3, os, hashlib, secrets
from datetime import datetime

# ── Database backend detection ─────────────────────────────
# Set DATABASE_URL env var to use PostgreSQL, e.g.:
#   DATABASE_URL=postgresql://user:pass@host:5432/dbname
# If not set, falls back to SQLite (development / single-server use).
_DATABASE_URL = os.environ.get("DATABASE_URL", "")
_USE_PG = _DATABASE_URL.startswith("postgres")

DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(os.path.dirname(__file__), "uon_buddy.db")


class _PgRow(dict):
    """Makes psycopg2 rows subscriptable like sqlite3.Row."""
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)
    def keys(self):
        return super().keys()


def _pg_row_factory(cursor, row):
    cols = [desc[0] for desc in cursor.description]
    return _PgRow(zip(cols, row))


def get_conn():
    if _USE_PG:
        try:
            import psycopg2
            import psycopg2.extras
        except ImportError:
            raise RuntimeError(
                "DATABASE_URL is set to PostgreSQL but psycopg2 is not installed. "
                "Run: pip install psycopg2-binary"
            )
        conn = psycopg2.connect(_DATABASE_URL)
        conn.autocommit = False
        # Wrap cursor so rows behave like sqlite3.Row (dict + index access)
        conn._row_factory = _pg_row_factory
        return conn
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn


def _placeholder():
    """Return the correct parameter placeholder for the active DB backend."""
    return "%s" if _USE_PG else "?"


def _adapt_sql(sql: str) -> str:
    """Convert SQLite-style ? placeholders to %s for PostgreSQL."""
    if _USE_PG:
        return sql.replace("?", "%s")
    return sql


def _cursor(conn):
    """Return a cursor with row-factory applied for PostgreSQL."""
    if _USE_PG:
        cur = conn.cursor()
        cur.row_factory = _pg_row_factory   # type: ignore[attr-defined]
        return cur
    return conn.cursor()


def _executescript(conn, sql: str):
    """Execute a multi-statement DDL script on either backend."""
    if _USE_PG:
        import psycopg2.extras
        with conn.cursor() as cur:
            # psycopg2 doesn't support executescript; split on ; and run individually
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if stmt:
                    cur.execute(stmt)
        conn.commit()
    else:
        conn.executescript(sql)

# ──────────────────────────────────────────────────────────
#  SCHEMA
# ──────────────────────────────────────────────────────────
def init_db():
    conn = get_conn()
    _schema = """
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
        level TEXT NOT NULL, duration INTEGER NOT NULL, department TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS modules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
        level INTEGER NOT NULL, credits INTEGER NOT NULL,
        description TEXT, leader_name TEXT, leader_email TEXT, semester TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS course_modules (
        course_id INTEGER REFERENCES courses(id),
        module_id INTEGER REFERENCES modules(id),
        year INTEGER NOT NULL, compulsory INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY (course_id, module_id)
    );
    CREATE TABLE IF NOT EXISTS deadlines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER REFERENCES modules(id),
        title TEXT NOT NULL, type TEXT NOT NULL,
        due_date TEXT NOT NULL, weight_pct INTEGER, submission_via TEXT DEFAULT 'NILE'
    );
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER REFERENCES modules(id),
        day TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL,
        session_type TEXT NOT NULL, room TEXT NOT NULL, campus TEXT DEFAULT 'Avenue Campus'
    );
    CREATE TABLE IF NOT EXISTS quiz_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER REFERENCES modules(id),
        topic TEXT NOT NULL, question_text TEXT NOT NULL, type TEXT NOT NULL,
        option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT,
        correct_answer TEXT NOT NULL, explanation TEXT, difficulty TEXT DEFAULT 'Medium'
    );
    CREATE TABLE IF NOT EXISTS faqs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL, keywords TEXT
    );
    CREATE TABLE IF NOT EXISTS campus_services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, description TEXT, location TEXT, hours TEXT, contact TEXT, website TEXT
    );

    -- ── AUTH & USER PROFILE ──────────────────────────────
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id   TEXT UNIQUE NOT NULL,
        name         TEXT NOT NULL,
        email        TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt         TEXT NOT NULL,
        course_id    INTEGER REFERENCES courses(id),
        year_of_study INTEGER DEFAULT 1,
        created_at   TEXT DEFAULT (datetime('now')),
        last_login   TEXT,
        semester_setup TEXT DEFAULT ''
    );

    -- ── PERSONAL TIMETABLE (from .ics upload) ───────────
    CREATE TABLE IF NOT EXISTS user_timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id  INTEGER REFERENCES users(id) ON DELETE CASCADE,
        day      TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time   TEXT NOT NULL,
        summary    TEXT NOT NULL,
        location   TEXT,
        lecturer   TEXT DEFAULT '',
        semester   TEXT DEFAULT 'current',
        source     TEXT DEFAULT 'ics'
    );

    -- ── QUIZ HISTORY ─────────────────────────────────────
    CREATE TABLE IF NOT EXISTS quiz_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,
        module_id  INTEGER REFERENCES modules(id),
        score      INTEGER, total INTEGER,
        pct        INTEGER,
        difficulty TEXT,
        timestamp  TEXT DEFAULT (datetime('now'))
    );

    -- ── REMINDERS ────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        deadline_id INTEGER REFERENCES deadlines(id) ON DELETE CASCADE,
        dismissed   INTEGER DEFAULT 0
    );

    -- ── GAMIFICATION — XP / STREAKS / LEVELS ────────────
    CREATE TABLE IF NOT EXISTS user_stats (
        user_id          INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        xp               INTEGER DEFAULT 0,
        streak_days      INTEGER DEFAULT 0,
        longest_streak   INTEGER DEFAULT 0,
        last_active_date TEXT DEFAULT '',
        daily_card_seen  TEXT DEFAULT '',
        total_quizzes    INTEGER DEFAULT 0,
        correct_answers  INTEGER DEFAULT 0,
        total_messages   INTEGER DEFAULT 0,
        memory_notes     TEXT DEFAULT ''
    );

    -- ── STAFF ────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS staff (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT NOT NULL,
        title   TEXT DEFAULT '',
        email   TEXT DEFAULT '',
        courses TEXT DEFAULT ''
    );

    -- ── GRADE TRACKER ────────────────────────────────────
    CREATE TABLE IF NOT EXISTS user_grades (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        module_code TEXT NOT NULL,
        module_name TEXT DEFAULT '',
        assessment  TEXT NOT NULL,
        mark        REAL NOT NULL,
        weight      REAL DEFAULT 100,
        created_at  TEXT DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_user_grades ON user_grades(user_id);

    -- ── EMAIL REMINDERS LOG ─────────────────────────────
    CREATE TABLE IF NOT EXISTS email_reminders_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        deadline_id INTEGER REFERENCES deadlines(id) ON DELETE CASCADE,
        days_before INTEGER NOT NULL,
        sent_at     TEXT DEFAULT (datetime('now')),
        UNIQUE(user_id, deadline_id, days_before)
    );

    -- ── ANNOUNCEMENTS ────────────────────────────────────
    CREATE TABLE IF NOT EXISTS announcements (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        message    TEXT NOT NULL,
        active     INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now'))
    );

    -- ── DAILY CHALLENGE LOG ──────────────────────────────
    CREATE TABLE IF NOT EXISTS daily_challenge_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        question_id INTEGER REFERENCES quiz_questions(id) ON DELETE SET NULL,
        date        TEXT NOT NULL,
        correct     INTEGER DEFAULT 0,
        xp_awarded  INTEGER DEFAULT 0,
        UNIQUE(user_id, date)
    );

    -- ── PAST PAPERS ──────────────────────────────────────
    CREATE TABLE IF NOT EXISTS past_papers (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER REFERENCES modules(id) ON DELETE CASCADE,
        title     TEXT NOT NULL,
        url       TEXT NOT NULL,
        year      INTEGER,
        created_at TEXT DEFAULT (datetime('now'))
    );

    -- ── UPLOADED COURSE DOCUMENTS ────────────────────────
    CREATE TABLE IF NOT EXISTS user_documents (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        module_id   INTEGER REFERENCES modules(id) ON DELETE SET NULL,
        filename    TEXT NOT NULL,
        file_type   TEXT NOT NULL,
        content_text TEXT,
        summary     TEXT,
        char_count  INTEGER DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_user_docs ON user_documents(user_id, module_id);

    -- ── PERSISTENT CHAT HISTORY ──────────────────────────
    CREATE TABLE IF NOT EXISTS chat_history (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,
        session_id TEXT NOT NULL,
        role       TEXT NOT NULL CHECK(role IN ('user','assistant')),
        content    TEXT NOT NULL,
        msg_type   TEXT DEFAULT 'chat',
        timestamp  TEXT DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_chat_history_user ON chat_history(user_id, timestamp);

    -- ── ADMIN ACCOUNTS ───────────────────────────────────
    CREATE TABLE IF NOT EXISTS admin_accounts (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt          TEXT NOT NULL,
        role          TEXT DEFAULT 'admin',
        created_at    TEXT DEFAULT (datetime('now')),
        last_login    TEXT
    );

    -- ── ADMIN AUDIT LOG ──────────────────────────────────
    CREATE TABLE IF NOT EXISTS admin_audit_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_user TEXT NOT NULL,
        action     TEXT NOT NULL,
        target     TEXT DEFAULT '',
        detail     TEXT DEFAULT '',
        timestamp  TEXT DEFAULT (datetime('now'))
    );

    -- ── PERSONAL MODULE LIST (student-curated) ────────────
    CREATE TABLE IF NOT EXISTS user_modules (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        module_code TEXT NOT NULL,
        module_name TEXT DEFAULT '',
        added_at    TEXT DEFAULT (datetime('now')),
        UNIQUE(user_id, module_code)
    );
    CREATE INDEX IF NOT EXISTS idx_user_modules ON user_modules(user_id);

    -- ── ACTIVE QUIZ STORAGE (avoids session cookie overflow) ─
    CREATE TABLE IF NOT EXISTS active_quiz (
        user_id      INTEGER NOT NULL,
        session_key  TEXT NOT NULL,
        questions_json TEXT NOT NULL,
        created_at   TEXT DEFAULT (datetime('now')),
        PRIMARY KEY (user_id, session_key)
    );

    -- ── EXTRACTED DEADLINES (from uploaded documents) ────────
    CREATE TABLE IF NOT EXISTS user_extracted_deadlines (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER REFERENCES users(id) ON DELETE CASCADE,
        doc_id       INTEGER REFERENCES user_documents(id) ON DELETE CASCADE,
        module_code  TEXT DEFAULT '',
        title        TEXT NOT NULL,
        due_date     TEXT DEFAULT '',
        description  TEXT DEFAULT '',
        leader_name  TEXT DEFAULT '',
        leader_email TEXT DEFAULT '',
        created_at   TEXT DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_user_ext_deadlines ON user_extracted_deadlines(user_id);
    """
    _executescript(conn, _schema)
    # ── Migrations: add columns to existing DBs ──────────────
    for migration in [
        "ALTER TABLE users ADD COLUMN semester_setup TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN created_at TEXT DEFAULT (datetime('now'))",
        "ALTER TABLE user_timetable ADD COLUMN lecturer TEXT DEFAULT ''",
        """CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            title TEXT DEFAULT '',
            email TEXT DEFAULT '',
            courses TEXT DEFAULT ''
        )""",
        """CREATE TABLE IF NOT EXISTS user_grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            module_code TEXT NOT NULL, module_name TEXT DEFAULT '',
            assessment TEXT NOT NULL, mark REAL NOT NULL,
            weight REAL DEFAULT 100,
            created_at TEXT DEFAULT (datetime('now'))
        )""",
        """CREATE TABLE IF NOT EXISTS email_reminders_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            deadline_id INTEGER REFERENCES deadlines(id) ON DELETE CASCADE,
            days_before INTEGER NOT NULL,
            sent_at TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, deadline_id, days_before)
        )""",
        """CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now'))
        )""",
        """CREATE TABLE IF NOT EXISTS daily_challenge_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            question_id INTEGER REFERENCES quiz_questions(id) ON DELETE SET NULL,
            date TEXT NOT NULL,
            correct INTEGER DEFAULT 0,
            xp_awarded INTEGER DEFAULT 0,
            UNIQUE(user_id, date)
        )""",
        """CREATE TABLE IF NOT EXISTS past_papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            module_id INTEGER REFERENCES modules(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            year INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""",
        # GDPR additions
        "ALTER TABLE users ADD COLUMN email_consent INTEGER DEFAULT 1",
        # Reminder preferences: how many days before deadline to send email (default 3)
        "ALTER TABLE users ADD COLUMN reminder_days INTEGER DEFAULT 3",
        """CREATE TABLE IF NOT EXISTS admin_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            last_login TEXT
        )""",
        """CREATE TABLE IF NOT EXISTS admin_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_user TEXT NOT NULL,
            action TEXT NOT NULL,
            target TEXT DEFAULT '',
            detail TEXT DEFAULT '',
            timestamp TEXT DEFAULT (datetime('now'))
        )""",
        """CREATE TABLE IF NOT EXISTS app_settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT ''
        )""",
        "ALTER TABLE admin_accounts ADD COLUMN role TEXT DEFAULT 'admin'",
        """CREATE TABLE IF NOT EXISTS user_modules (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
            module_code TEXT NOT NULL,
            module_name TEXT DEFAULT '',
            added_at    TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, module_code)
        )""",
        "CREATE INDEX IF NOT EXISTS idx_user_modules ON user_modules(user_id)",
        """CREATE TABLE IF NOT EXISTS active_quiz (
            user_id INTEGER NOT NULL,
            session_key TEXT NOT NULL,
            questions_json TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (user_id, session_key)
        )""",
        """CREATE TABLE IF NOT EXISTS user_extracted_deadlines (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER REFERENCES users(id) ON DELETE CASCADE,
            doc_id       INTEGER REFERENCES user_documents(id) ON DELETE CASCADE,
            module_code  TEXT DEFAULT '',
            title        TEXT NOT NULL,
            due_date     TEXT DEFAULT '',
            description  TEXT DEFAULT '',
            leader_name  TEXT DEFAULT '',
            leader_email TEXT DEFAULT '',
            created_at   TEXT DEFAULT (datetime('now'))
        )""",
        "CREATE INDEX IF NOT EXISTS idx_user_ext_deadlines ON user_extracted_deadlines(user_id)",
        # Daily challenge flag — separates challenge-pool questions from module quiz questions
        "ALTER TABLE quiz_questions ADD COLUMN is_daily_challenge INTEGER DEFAULT 0",
    ]:
        try:
            conn2 = get_conn()
            conn2.execute(migration)
            conn2.commit(); conn2.close()
        except Exception:
            pass  # column already exists
    conn.commit(); conn.close()

# ──────────────────────────────────────────────────────────
#  SEMESTER / ONBOARDING HELPERS
# ──────────────────────────────────────────────────────────
def get_semester_label() -> str:
    """Return a stable semester key, e.g. '2025-26-S1' or '2025-26-S2'."""
    now = datetime.now()
    year = now.year
    month = now.month
    # Autumn semester: Sep–Jan  → label as <year>-<year+1>-S1
    # Spring semester: Feb–Jun  → label as <year-1>-<year>-S2
    # Summer (Jul–Aug): return empty — no onboarding prompt in summer
    if month >= 9:        # Sep-Dec: start of Autumn
        return f"{year}-{year+1}-S1"
    elif month == 1:      # Jan: still in Autumn of previous academic year
        return f"{year-1}-{year}-S1"
    elif 2 <= month <= 6: # Spring
        return f"{year-1}-{year}-S2"
    else:                 # Jul-Aug: summer, no prompt
        return ""

def needs_onboarding(user_id) -> dict:
    """
    Returns dict {needed, semester, has_timetable, has_docs}.
    needed=True if user hasn't set up for the current semester.
    """
    label = get_semester_label()
    if not label:
        return {"needed": False, "semester": "", "has_timetable": False, "has_docs": False}
    with get_conn() as c:
        u = c.execute("SELECT semester_setup FROM users WHERE id=?", (user_id,)).fetchone()
        setup = (u["semester_setup"] or "") if u else ""
        ht = c.execute("SELECT COUNT(*) FROM user_timetable WHERE user_id=?", (user_id,)).fetchone()[0] > 0
        hd = c.execute("SELECT COUNT(*) FROM user_documents WHERE user_id=?", (user_id,)).fetchone()[0] > 0
    return {
        "needed":        setup != label,
        "semester":      label,
        "has_timetable": ht,
        "has_docs":      hd,
    }

def mark_onboarding_done(user_id, semester_label: str):
    """Mark this semester's onboarding as complete for the user."""
    with get_conn() as c:
        c.execute("UPDATE users SET semester_setup=? WHERE id=?", (semester_label, user_id))

# ──────────────────────────────────────────────────────────
#  AUTH HELPERS
# ──────────────────────────────────────────────────────────
def _hash(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()

def register_user(student_id, name, email, password, course_id=None, year=1, email_consent=True):
    salt = secrets.token_hex(16)
    pw   = _hash(password, salt)
    try:
        with get_conn() as c:
            c.execute(
                "INSERT INTO users (student_id,name,email,password_hash,salt,course_id,year_of_study,email_consent) VALUES (?,?,?,?,?,?,?,?)",
                (student_id.upper(), name, email.lower(), pw, salt, course_id, year, 1 if email_consent else 0)
            )
        return True, "Account created!"
    except Exception as e:
        _es = str(e).lower()
        # Catch both SQLite IntegrityError and psycopg2 UniqueViolation
        if "unique" in _es or "duplicate" in _es or "integrity" in _es:
            if "student_id" in _es: return False, "Student ID already registered."
            if "email"      in _es: return False, "Email already registered."
            return False, "An account with those details already exists."
        raise

def login_user(student_id, password):
    with get_conn() as c:
        u = c.execute("SELECT * FROM users WHERE UPPER(student_id)=UPPER(?)", (student_id,)).fetchone()
    if not u: return None, "Student ID not found."
    if _hash(password, u["salt"]) != u["password_hash"]: return None, "Incorrect password."
    with get_conn() as c:
        c.execute("UPDATE users SET last_login=datetime('now') WHERE id=?", (u["id"],))
    return dict(u), "Login successful!"

def get_user(user_id):
    with get_conn() as c:
        return c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()

def update_user_profile(user_id, course_id, year):
    with get_conn() as c:
        c.execute("UPDATE users SET course_id=?,year_of_study=? WHERE id=?", (course_id, year, user_id))

# ──────────────────────────────────────────────────────────
#  TIMETABLE HELPERS
# ──────────────────────────────────────────────────────────
def save_user_timetable(user_id, events: list, semester="current"):
    with get_conn() as c:
        c.execute("DELETE FROM user_timetable WHERE user_id=? AND semester=?", (user_id, semester))
        c.executemany(
            "INSERT INTO user_timetable (user_id,day,start_time,end_time,summary,location,lecturer,semester) VALUES (?,?,?,?,?,?,?,?)",
            [(user_id, e["day"], e["start_time"], e["end_time"], e["summary"],
              e.get("location",""), e.get("lecturer",""), semester)
             for e in events]
        )
    return len(events)

def update_timetable_lecturer(user_id, entry_id, lecturer: str):
    """Set or update the lecturer name for a specific timetable entry."""
    with get_conn() as c:
        c.execute(
            "UPDATE user_timetable SET lecturer=? WHERE id=? AND user_id=?",
            (lecturer.strip(), entry_id, user_id)
        )
    return True

def get_user_timetable(user_id, day=None, semester=None):
    q = "SELECT * FROM user_timetable WHERE user_id=?"
    p = [user_id]
    if day:
        q += " AND LOWER(day)=LOWER(?)"
        p.append(day)
    if semester and semester in ("S1","S2"):
        q += " AND semester=?"
        p.append(semester)
    q += " ORDER BY CASE day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 ELSE 6 END, start_time"
    with get_conn() as c:
        return c.execute(q, p).fetchall()

def has_timetable(user_id):
    with get_conn() as c:
        n = c.execute("SELECT COUNT(*) FROM user_timetable WHERE user_id=?", (user_id,)).fetchone()[0]
    return n > 0

# ──────────────────────────────────────────────────────────
#  REMINDERS
# ──────────────────────────────────────────────────────────
def get_upcoming_reminders(user_id, days=14):
    """Return upcoming reminders from user-uploaded assessment briefs only."""
    with get_conn() as c:
        rows = c.execute("""
            SELECT ued.*, ud.filename,
                   CAST(julianday(ued.due_date) - julianday('now') AS INTEGER) AS days_left
            FROM user_extracted_deadlines ued
            LEFT JOIN user_documents ud ON ud.id = ued.doc_id
            WHERE ued.user_id=?
              AND ued.due_date >= date('now')
              AND ued.due_date <= date('now', ? || ' days')
              AND ued.title != ''
            ORDER BY ued.due_date ASC LIMIT 8
        """, (user_id, str(days))).fetchall()
        return [dict(r) for r in rows]

def dismiss_reminder(user_id, deadline_id):
    with get_conn() as c:
        c.execute("INSERT OR REPLACE INTO reminders (user_id,deadline_id,dismissed) VALUES (?,?,1)",
                  (user_id, deadline_id))

# ──────────────────────────────────────────────────────────
#  QUIZ
# ──────────────────────────────────────────────────────────
def save_quiz_result(user_id, module_id, score, total, difficulty=None):
    pct = int(score/total*100) if total else 0
    with get_conn() as c:
        c.execute("INSERT INTO quiz_results (user_id,module_id,score,total,pct,difficulty) VALUES (?,?,?,?,?,?)",
                  (user_id, module_id, score, total, pct, difficulty))

def get_quiz_history(user_id, limit=5):
    with get_conn() as c:
        return c.execute("""
            SELECT qr.*, m.code, m.name FROM quiz_results qr
            JOIN modules m ON qr.module_id=m.id
            WHERE qr.user_id=? ORDER BY qr.timestamp DESC LIMIT ?
        """, (user_id, limit)).fetchall()

def get_quiz_questions(module_id=None, difficulty=None, count=5):
    q = "SELECT * FROM quiz_questions WHERE 1=1"
    p = []
    if module_id: q += " AND module_id=?"; p.append(module_id)
    if difficulty: q += " AND LOWER(difficulty)=LOWER(?)"; p.append(difficulty)
    q += " ORDER BY RANDOM() LIMIT ?"; p.append(count)
    with get_conn() as c:
        return c.execute(q, p).fetchall()

# ──────────────────────────────────────────────────────────
#  GENERAL QUERIES
# ──────────────────────────────────────────────────────────
def get_module_by_code(code):
    with get_conn() as c:
        row = c.execute("SELECT * FROM modules WHERE UPPER(code)=UPPER(?)", (code,)).fetchone()
        return dict(row) if row else None

def get_timetable_entry(user_id: int, entry_id: int) -> dict | None:
    """Fetch a single user timetable row by ID (ownership-checked)."""
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM user_timetable WHERE id=? AND user_id=?",
            (entry_id, user_id)
        ).fetchone()
        return dict(row) if row else None

def get_module_leader_name(module_code: str) -> str:
    """Return the leader_name for a module code, or '' if not set."""
    with get_conn() as c:
        row = c.execute(
            "SELECT leader_name FROM modules WHERE UPPER(code)=UPPER(?)", (module_code,)
        ).fetchone()
    if row and row["leader_name"] and row["leader_name"].strip() not in ("", "None"):
        return row["leader_name"].strip()
    return ""

def update_module_leader_if_empty(module_code: str, leader_name: str, leader_email: str = "") -> bool:
    """
    Update modules.leader_name (and optionally leader_email) only when the
    current value is null / empty / 'None'. Safe to call from student input.
    Returns True if a row was updated.
    """
    code = module_code.strip().upper()
    name = leader_name.strip()
    if not code or not name:
        return False
    with get_conn() as c:
        params = [name]
        set_clause = "leader_name=?"
        if leader_email and leader_email.strip():
            set_clause += ", leader_email=?"
            params.append(leader_email.strip())
        params.append(code)
        cur = c.execute(
            f"UPDATE modules SET {set_clause} WHERE UPPER(code)=? "
            "AND (leader_name IS NULL OR TRIM(leader_name)='' OR leader_name='None')",
            params
        )
        return cur.rowcount > 0

def search_modules(term):
    t = f"%{term}%"
    with get_conn() as c:
        return c.execute("SELECT * FROM modules WHERE UPPER(code) LIKE UPPER(?) OR LOWER(name) LIKE LOWER(?)", (t,t)).fetchall()

def get_deadlines_for_module(module_id):
    with get_conn() as c:
        return c.execute("SELECT * FROM deadlines WHERE module_id=? ORDER BY due_date", (module_id,)).fetchall()

def get_timetable_for_module(module_id):
    with get_conn() as c:
        return c.execute(
            "SELECT * FROM timetable WHERE module_id=? ORDER BY CASE day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 END, start_time",
            (module_id,)).fetchall()

def get_timetable_for_day(day):
    with get_conn() as c:
        return c.execute(
            "SELECT t.*, m.code, m.name FROM timetable t JOIN modules m ON t.module_id=m.id WHERE LOWER(t.day)=LOWER(?) ORDER BY t.start_time",
            (day,)).fetchall()

def get_all_deadlines(days_ahead=30):
    with get_conn() as c:
        return c.execute(
            "SELECT d.*, m.code, m.name FROM deadlines d JOIN modules m ON d.module_id=m.id WHERE d.due_date >= date('now') AND d.due_date <= date('now', ? || ' days') ORDER BY d.due_date",
            (str(days_ahead),)).fetchall()

def get_faqs_by_keyword(kw):
    k = f"%{kw}%"
    with get_conn() as c:
        return c.execute(
            "SELECT * FROM faqs WHERE LOWER(keywords) LIKE LOWER(?) OR LOWER(question) LIKE LOWER(?) OR LOWER(answer) LIKE LOWER(?)",
            (k,k,k)).fetchall()

def get_service(kw):
    k = f"%{kw}%"
    with get_conn() as c:
        return c.execute("SELECT * FROM campus_services WHERE LOWER(name) LIKE LOWER(?) OR LOWER(description) LIKE LOWER(?)", (k,k)).fetchall()

def get_all_courses():
    with get_conn() as c:
        return c.execute("SELECT * FROM courses ORDER BY level, name").fetchall()

# ──────────────────────────────────────────────────────────
#  STAFF
# ──────────────────────────────────────────────────────────
def get_staff_for_course(course_code: str) -> list:
    """
    Return list of staff dicts who teach a given course code.
    Matches against the comma-separated `courses` column.
    """
    with get_conn() as c:
        rows = c.execute(
            """SELECT * FROM staff
               WHERE (',' || courses || ',') LIKE ('%,' || ? || ',%')
               ORDER BY name""",
            (course_code.upper(),)
        ).fetchall()
    return [dict(r) for r in rows]

def get_all_staff() -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM staff ORDER BY name").fetchall()]

def upsert_staff_email(staff_id: int, email: str):
    """Update a staff member's email."""
    with get_conn() as c:
        c.execute("UPDATE staff SET email=? WHERE id=?", (email.strip(), staff_id))

# ──────────────────────────────────────────────────────────
#  GRADE TRACKER
# ──────────────────────────────────────────────────────────
def add_grade(user_id, module_code, module_name, assessment, mark, weight=100):
    with get_conn() as c:
        c.execute(
            "INSERT INTO user_grades (user_id,module_code,module_name,assessment,mark,weight) VALUES (?,?,?,?,?,?)",
            (user_id, module_code.upper(), module_name, assessment, float(mark), float(weight))
        )

def get_grades(user_id):
    with get_conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM user_grades WHERE user_id=? ORDER BY module_code, created_at",
            (user_id,)
        ).fetchall()]

def delete_grade(user_id, grade_id):
    with get_conn() as c:
        c.execute("DELETE FROM user_grades WHERE id=? AND user_id=?", (grade_id, user_id))

def get_grade_summary(user_id):
    """
    Returns per-module weighted average and overall average.
    Also predicts degree classification.
    """
    grades = get_grades(user_id)
    if not grades:
        return {"modules": {}, "overall": None, "classification": None}

    modules = {}
    for g in grades:
        code = g["module_code"]
        if code not in modules:
            modules[code] = {"name": g["module_name"] or code, "entries": []}
        modules[code]["entries"].append(g)

    for code, data in modules.items():
        entries = data["entries"]
        total_w = sum(e["weight"] for e in entries)
        if total_w > 0:
            wa = sum(e["mark"] * e["weight"] for e in entries) / total_w
        else:
            wa = sum(e["mark"] for e in entries) / len(entries)
        data["weighted_avg"] = round(wa, 1)
        data["count"] = len(entries)

    all_avgs = [d["weighted_avg"] for d in modules.values()]
    overall = round(sum(all_avgs) / len(all_avgs), 1) if all_avgs else None

    classification = None
    if overall is not None:
        if overall >= 70:   classification = "First Class (1st)"
        elif overall >= 60: classification = "Upper Second (2:1)"
        elif overall >= 50: classification = "Lower Second (2:2)"
        elif overall >= 40: classification = "Third Class (3rd)"
        else:               classification = "Below Pass (Fail)"

    return {"modules": modules, "overall": overall, "classification": classification}

# ──────────────────────────────────────────────────────────
#  ADMIN STATS
# ──────────────────────────────────────────────────────────
def get_admin_stats() -> dict:
    """Aggregate stats for the admin dashboard."""
    from datetime import datetime, timedelta
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    today    = datetime.now().strftime("%Y-%m-%d")

    with get_conn() as c:
        total_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_week = c.execute(
            "SELECT COUNT(DISTINCT user_id) FROM user_stats WHERE last_active_date >= ?",
            (week_ago,)
        ).fetchone()[0]
        active_today = c.execute(
            "SELECT COUNT(DISTINCT user_id) FROM user_stats WHERE last_active_date = ?",
            (today,)
        ).fetchone()[0]
        total_messages = c.execute(
            "SELECT COUNT(*) FROM chat_history WHERE role='user'"
        ).fetchone()[0]
        total_quizzes = c.execute("SELECT COUNT(*) FROM quiz_results").fetchone()[0]
        avg_quiz_pct  = c.execute("SELECT AVG(pct) FROM quiz_results").fetchone()[0]

        # Quiz stats per module (top 10)
        quiz_by_module = c.execute("""
            SELECT m.code, m.name,
                   COUNT(qr.id) AS attempts,
                   ROUND(AVG(qr.pct),1) AS avg_pct,
                   MAX(qr.pct) AS best_pct
            FROM quiz_results qr
            JOIN modules m ON qr.module_id=m.id
            GROUP BY m.id ORDER BY attempts DESC LIMIT 10
        """).fetchall()

        # Top users by XP
        top_users = c.execute("""
            SELECT u.name, u.student_id, us.xp, us.streak_days, us.total_messages
            FROM user_stats us JOIN users u ON us.user_id=u.id
            ORDER BY us.xp DESC LIMIT 10
        """).fetchall()

        # Recent registrations (last 5)
        recent_users = c.execute("""
            SELECT name, student_id, created_at FROM users ORDER BY id DESC LIMIT 5
        """).fetchall()

        # Most-used intents (approximate via common keywords in chat_history)
        intent_counts = c.execute("""
            SELECT
              CASE
                WHEN LOWER(content) LIKE '%timetable%' OR LOWER(content) LIKE '%schedule%' THEN 'Timetable'
                WHEN LOWER(content) LIKE '%deadline%' OR LOWER(content) LIKE '%due%' THEN 'Deadlines'
                WHEN LOWER(content) LIKE '%quiz%' OR LOWER(content) LIKE '%test me%' THEN 'Quiz'
                WHEN LOWER(content) LIKE '%csy%' OR LOWER(content) LIKE '%module%' THEN 'Module Info'
                WHEN LOWER(content) LIKE '%grade%' OR LOWER(content) LIKE '%mark%' THEN 'Grades'
                WHEN LOWER(content) LIKE '%staff%' OR LOWER(content) LIKE '%lecturer%' THEN 'Staff'
                WHEN LOWER(content) LIKE '%library%' OR LOWER(content) LIKE '%wifi%' OR LOWER(content) LIKE '%print%' THEN 'Campus FAQ'
                ELSE 'General Chat'
              END AS topic,
              COUNT(*) AS cnt
            FROM chat_history WHERE role='user'
            GROUP BY topic ORDER BY cnt DESC
        """).fetchall()

    return {
        "total_users":   total_users,
        "active_week":   active_week,
        "active_today":  active_today,
        "total_messages": total_messages,
        "total_quizzes": total_quizzes,
        "avg_quiz_pct":  round(avg_quiz_pct or 0, 1),
        "quiz_by_module": [dict(r) for r in quiz_by_module],
        "top_users":     [dict(r) for r in top_users],
        "recent_users":  [dict(r) for r in recent_users],
        "intent_counts": [dict(r) for r in intent_counts],
    }

def delete_user(user_id: int) -> bool:
    """
    Permanently delete a user and all their data (CASCADE handles related rows).
    Returns True if a row was actually deleted.
    """
    with get_conn() as c:
        cur = c.execute("DELETE FROM users WHERE id=?", (user_id,))
        return cur.rowcount > 0

def get_all_users():
    """Return all users with optional stats (for admin listing)."""
    with get_conn() as c:
        users = [dict(r) for r in c.execute(
            "SELECT id, name, student_id, email, email_consent, "
            "       COALESCE(created_at, last_login, '') AS created_at "
            "FROM users ORDER BY id DESC"
        ).fetchall()]
        # Attach stats where available
        stats_map = {
            r["user_id"]: dict(r)
            for r in c.execute(
                "SELECT user_id, xp, streak_days, last_active_date FROM user_stats"
            ).fetchall()
        }
        for u in users:
            s = stats_map.get(u["id"], {})
            u["xp"]              = s.get("xp", 0)
            u["streak_days"]     = s.get("streak_days", 0)
            u["last_active_date"]= s.get("last_active_date", "—")
        return users

def get_quiz_history_by_module(user_id) -> dict:
    """
    Returns per-module quiz history for the improvement path.
    Returns a dict: {module_code: [{score,total,pct,difficulty,timestamp}, ...]}
    """
    with get_conn() as c:
        rows = c.execute("""
            SELECT m.code, qr.score, qr.total, qr.pct, qr.difficulty, qr.timestamp
            FROM quiz_results qr JOIN modules m ON qr.module_id=m.id
            WHERE qr.user_id=? ORDER BY qr.timestamp ASC
        """, (user_id,)).fetchall()

    result = {}
    for r in rows:
        code = r["code"]
        if code not in result:
            result[code] = []
        result[code].append({
            "score": r["score"], "total": r["total"],
            "pct": r["pct"], "difficulty": r["difficulty"],
            "timestamp": r["timestamp"]
        })
    return result

# ──────────────────────────────────────────────────────────
#  PERSISTENT CHAT HISTORY
# ──────────────────────────────────────────────────────────
def save_chat_message(user_id, session_id, role, content, msg_type="chat"):
    with get_conn() as c:
        c.execute(
            "INSERT INTO chat_history (user_id,session_id,role,content,msg_type) VALUES (?,?,?,?,?)",
            (user_id, session_id, role, content[:4000], msg_type)
        )

def get_chat_history(user_id, limit=100, session_id=None):
    q = "SELECT * FROM chat_history WHERE user_id=?"
    p = [user_id]
    if session_id:
        q += " AND session_id=?"
        p.append(session_id)
    q += " ORDER BY timestamp DESC LIMIT ?"
    p.append(limit)
    with get_conn() as c:
        rows = c.execute(q, p).fetchall()
    return list(reversed([dict(r) for r in rows]))  # chronological order

def get_chat_sessions(user_id, limit=20):
    """Return distinct session IDs with first message preview."""
    with get_conn() as c:
        return c.execute("""
            SELECT session_id,
                   MIN(timestamp) as started_at,
                   COUNT(*) as msg_count,
                   (SELECT content FROM chat_history h2
                    WHERE h2.user_id=ch.user_id AND h2.session_id=ch.session_id AND h2.role='user'
                    ORDER BY h2.timestamp ASC LIMIT 1) as preview
            FROM chat_history ch
            WHERE user_id=?
            GROUP BY session_id
            ORDER BY started_at DESC
            LIMIT ?
        """, (user_id, limit)).fetchall()

def delete_chat_message(user_id, message_id):
    with get_conn() as c:
        c.execute("DELETE FROM chat_history WHERE id=? AND user_id=?", (message_id, user_id))

def clear_chat_history(user_id, session_id=None):
    with get_conn() as c:
        if session_id:
            c.execute("DELETE FROM chat_history WHERE user_id=? AND session_id=?", (user_id, session_id))
        else:
            c.execute("DELETE FROM chat_history WHERE user_id=?", (user_id,))

# ──────────────────────────────────────────────────────────
#  USER DOCUMENTS (course file uploads)
# ──────────────────────────────────────────────────────────
def save_document(user_id, module_id, filename, file_type, content_text):
    char_count = len(content_text) if content_text else 0
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO user_documents (user_id,module_id,filename,file_type,content_text,char_count) VALUES (?,?,?,?,?,?)",
            (user_id, module_id or None, filename, file_type, content_text, char_count)
        )
        return cur.lastrowid

def get_documents(user_id, module_id=None):
    q = "SELECT id,user_id,module_id,filename,file_type,char_count,created_at FROM user_documents WHERE user_id=?"
    p = [user_id]
    if module_id:
        q += " AND module_id=?"
        p.append(module_id)
    q += " ORDER BY created_at DESC"
    with get_conn() as c:
        return [dict(r) for r in c.execute(q, p).fetchall()]

def get_document_text(doc_id, user_id):
    """Fetch full content_text for a specific doc (only if owned by user)."""
    with get_conn() as c:
        row = c.execute("SELECT content_text FROM user_documents WHERE id=? AND user_id=?", (doc_id, user_id)).fetchone()
    return row["content_text"] if row else None

def update_document_summary(doc_id, summary: str):
    with get_conn() as c:
        c.execute("UPDATE user_documents SET summary=? WHERE id=?", (summary[:3000], doc_id))

def get_documents_for_rag(user_id, module_id=None):
    """
    Return list of dicts with filename, summary, module_id.
    Used for RAG injection — summaries only, never raw text.
    """
    q = """SELECT id, filename, file_type, module_id, summary
           FROM user_documents
           WHERE user_id=? AND summary IS NOT NULL AND summary != ''"""
    p = [user_id]
    if module_id:
        q += " AND (module_id=? OR module_id IS NULL)"
        p.append(module_id)
    q += " ORDER BY created_at DESC LIMIT 5"
    with get_conn() as c:
        return [dict(r) for r in c.execute(q, p).fetchall()]

def get_all_document_texts(user_id, module_id=None):
    """Return list of (filename, content_text) for RAG injection."""
    q = "SELECT filename, content_text FROM user_documents WHERE user_id=? AND content_text IS NOT NULL AND content_text != ''"
    p = [user_id]
    if module_id:
        q += " AND (module_id=? OR module_id IS NULL)"
        p.append(module_id)
    with get_conn() as c:
        return [(r["filename"], r["content_text"]) for r in c.execute(q, p).fetchall()]

def delete_document(doc_id, user_id):
    with get_conn() as c:
        c.execute("DELETE FROM user_documents WHERE id=? AND user_id=?", (doc_id, user_id))

def get_modules_for_user(user_id, year=None):
    """
    Return the modules linked to the user's enrolled course (and optionally year).
    Falls back to all modules for the course if year is not specified.
    Returns list of dicts: {code, name, level, credits, semester, year, compulsory}
    """
    with get_conn() as c:
        q = """
            SELECT m.code, m.name, m.level, m.credits, m.semester,
                   cm.year, cm.compulsory
            FROM users u
            JOIN course_modules cm ON cm.course_id = u.course_id
            JOIN modules m ON m.id = cm.module_id
            WHERE u.id = ?
        """
        params = [user_id]
        if year:
            q += " AND cm.year = ?"
            params.append(year)
        q += " ORDER BY cm.year, m.code"
        rows = c.execute(q, params).fetchall()
        return [dict(r) for r in rows]

# ──────────────────────────────────────────────────────────
#  GAMIFICATION — XP / STREAKS / LEVELS
# ──────────────────────────────────────────────────────────

LEVELS = [
    (0,     "Fresher",           "🐣"),
    (150,   "First Year",        "📚"),
    (400,   "Sophomore",         "💡"),
    (800,   "Third Year",        "🔥"),
    (1500,  "Final Year",        "⚡"),
    (2500,  "Graduate",          "🎓"),
    (4000,  "Postgrad",          "🧠"),
    (6000,  "Dean's List",       "🏆"),
    (9000,  "UON Legend",        "👑"),
]

XP_EVENTS = {
    "login":            10,
    "chat_message":      2,
    "quiz_correct":     25,
    "quiz_wrong":        5,
    "quiz_complete":    15,
    "file_upload":      20,
    "streak_7":         50,
    "streak_30":       200,
    "daily_challenge":  30,
}

def get_level_info(xp: int) -> dict:
    """Return current level name, emoji, xp needed for next level."""
    level_name, level_emoji, next_xp = LEVELS[-1][1], LEVELS[-1][2], None
    for i, (threshold, name, emoji) in enumerate(LEVELS):
        if xp < threshold:
            # Guard: when i==0 the user has less XP than even the first threshold,
            # so they're at the very first level (index 0), not index -1 (last level).
            idx = max(i - 1, 0)
            level_name  = LEVELS[idx][1]
            level_emoji = LEVELS[idx][2]
            next_xp     = threshold
            break
    else:
        level_name  = LEVELS[-1][1]
        level_emoji = LEVELS[-1][2]
        next_xp     = None
    prev_xp = 0
    for i, (threshold, name, emoji) in enumerate(LEVELS):
        if name == level_name:
            prev_xp = threshold
            break
    return {
        "name":     level_name,
        "emoji":    level_emoji,
        "xp":       xp,
        "prev_xp":  prev_xp,
        "next_xp":  next_xp,
        "progress": round((xp - prev_xp) / (next_xp - prev_xp) * 100) if next_xp else 100,
    }

def _ensure_stats(conn, user_id):
    conn.execute(
        "INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)", (user_id,)
    )

def get_user_stats(user_id) -> dict:
    with get_conn() as c:
        _ensure_stats(c, user_id)
        row = c.execute("SELECT * FROM user_stats WHERE user_id=?", (user_id,)).fetchone()
        stats = dict(row)
        stats["level"] = get_level_info(stats["xp"])
        return stats

def award_xp(user_id, event: str) -> dict:
    """
    Award XP for an event. Returns dict with xp_gained, new_xp, levelled_up, level.
    """
    amount = XP_EVENTS.get(event, 0)
    if amount == 0:
        return {}
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        _ensure_stats(c, user_id)
        old = dict(c.execute("SELECT xp FROM user_stats WHERE user_id=?", (user_id,)).fetchone())
        old_level = get_level_info(old["xp"])["name"]

        c.execute("UPDATE user_stats SET xp = xp + ? WHERE user_id=?", (amount, user_id))

        # update message counter if relevant
        if event == "chat_message":
            c.execute("UPDATE user_stats SET total_messages = total_messages + 1 WHERE user_id=?", (user_id,))

        new_xp = old["xp"] + amount
        new_level = get_level_info(new_xp)
        levelled_up = new_level["name"] != old_level

        return {
            "xp_gained":   amount,
            "new_xp":      new_xp,
            "levelled_up": levelled_up,
            "level":       new_level,
        }

def update_streak(user_id) -> dict:
    """
    Call once per session (on login / first chat). Returns streak info.
    Increments streak if last active was yesterday, resets if gap > 1 day.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        _ensure_stats(c, user_id)
        row = dict(c.execute(
            "SELECT streak_days, longest_streak, last_active_date FROM user_stats WHERE user_id=?",
            (user_id,)
        ).fetchone())

        last = row["last_active_date"]
        streak = row["streak_days"]
        bonus_xp = 0

        if last == today:
            pass  # already counted today
        else:
            from datetime import date, timedelta
            try:
                last_date = date.fromisoformat(last) if last else None
                yesterday = date.today() - timedelta(days=1)
                if last_date == yesterday:
                    streak += 1
                elif last_date != date.today():
                    streak = 1  # reset
            except Exception:
                streak = 1

            longest = max(streak, row["longest_streak"])
            c.execute(
                "UPDATE user_stats SET streak_days=?, longest_streak=?, last_active_date=? WHERE user_id=?",
                (streak, longest, today, user_id)
            )

            # Bonus XP for streak milestones
            if streak % 30 == 0:
                c.execute("UPDATE user_stats SET xp = xp + 200 WHERE user_id=?", (user_id,))
                bonus_xp = 200
            elif streak % 7 == 0:
                c.execute("UPDATE user_stats SET xp = xp + 50 WHERE user_id=?", (user_id,))
                bonus_xp = 50

        # fetch fresh
        row2 = dict(c.execute("SELECT xp, streak_days, longest_streak FROM user_stats WHERE user_id=?", (user_id,)).fetchone())
        return {
            "streak":        row2["streak_days"],
            "longest":       row2["longest_streak"],
            "bonus_xp":      bonus_xp,
            "is_new_today":  last != today,
        }

def mark_daily_card_seen(user_id):
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        _ensure_stats(c, user_id)
        c.execute("UPDATE user_stats SET daily_card_seen=? WHERE user_id=?", (today, user_id))

def daily_card_needed(user_id) -> bool:
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        _ensure_stats(c, user_id)
        row = c.execute("SELECT daily_card_seen FROM user_stats WHERE user_id=?", (user_id,)).fetchone()
        return row["daily_card_seen"] != today

def update_quiz_stats(user_id, correct: int, total: int):
    with get_conn() as c:
        _ensure_stats(c, user_id)
        c.execute(
            "UPDATE user_stats SET total_quizzes=total_quizzes+1, correct_answers=correct_answers+? WHERE user_id=?",
            (correct, user_id)
        )

def get_memory_notes(user_id) -> str:
    with get_conn() as c:
        _ensure_stats(c, user_id)
        row = c.execute("SELECT memory_notes FROM user_stats WHERE user_id=?", (user_id,)).fetchone()
        return row["memory_notes"] or ""

# ──────────────────────────────────────────────────────────
#  MEMORY NOTES (clear + append)
# ──────────────────────────────────────────────────────────
def save_memory_note(user_id: int, note: str):
    with get_conn() as c:
        _ensure_stats(c, user_id)
        row = c.execute("SELECT memory_notes FROM user_stats WHERE user_id=?", (user_id,)).fetchone()
        existing = (row["memory_notes"] or "").strip()
        combined = (existing + "\n" + note.strip()).strip() if existing else note.strip()
        # Keep last 2000 chars to avoid bloat
        if len(combined) > 2000:
            combined = combined[-2000:]
        c.execute("UPDATE user_stats SET memory_notes=? WHERE user_id=?", (combined, user_id))

def clear_memory_notes(user_id: int):
    with get_conn() as c:
        c.execute("UPDATE user_stats SET memory_notes='' WHERE user_id=?", (user_id,))

# ──────────────────────────────────────────────────────────
#  EMAIL REMINDERS
# ──────────────────────────────────────────────────────────
def get_deadlines_for_email_reminders(days_before: int) -> list:
    """
    Returns rows of (user_id, name, email, deadline_id, title, due_date,
    module_code, mod_name, weight_pct) for users whose course has a deadline
    due in exactly `days_before` days, where we haven't sent this reminder yet.
    Uses Python-side date calculation for SQLite + PostgreSQL compatibility.
    """
    from datetime import timedelta
    target_date = (datetime.now() + timedelta(days=days_before)).strftime("%Y-%m-%d")
    sql = _adapt_sql("""
        SELECT DISTINCT
            u.id AS user_id, u.name, u.email,
            ued.id AS deadline_id, ued.title, ued.due_date, ued.description AS weight_pct,
            ued.module_code, ued.module_code AS mod_name
        FROM users u
        JOIN user_extracted_deadlines ued ON ued.user_id = u.id
        LEFT JOIN email_reminders_log erl
            ON erl.user_id = u.id
           AND erl.deadline_id = ued.id
           AND erl.days_before = ?
        WHERE u.email IS NOT NULL AND u.email != ''
          AND (u.email_consent IS NULL OR u.email_consent = 1)
          AND ued.title != ''
          AND substr(ued.due_date, 1, 10) = ?
          AND erl.id IS NULL
    """)
    with get_conn() as c:
        return [dict(r) for r in c.execute(sql, (days_before, target_date)).fetchall()]

def mark_email_reminder_sent(user_id: int, deadline_id: int, days_before: int):
    with get_conn() as c:
        c.execute("""
            INSERT OR IGNORE INTO email_reminders_log (user_id, deadline_id, days_before)
            VALUES (?,?,?)
        """, (user_id, deadline_id, days_before))

# ──────────────────────────────────────────────────────────
#  ANNOUNCEMENTS
# ──────────────────────────────────────────────────────────
def get_active_announcement() -> dict | None:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM announcements WHERE active=1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None

def set_announcement(message: str):
    with get_conn() as c:
        c.execute("UPDATE announcements SET active=0")  # deactivate old ones
        c.execute("INSERT INTO announcements (message, active) VALUES (?,1)", (message,))

def clear_announcement():
    with get_conn() as c:
        c.execute("UPDATE announcements SET active=0")

# ──────────────────────────────────────────────────────────
#  DAILY CHALLENGE
# ──────────────────────────────────────────────────────────
def get_todays_challenge(user_id: int) -> dict | None:
    """Get today's challenge question (same for everyone, random but seeded by date)."""
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        # Check if user already answered today
        done = c.execute(
            "SELECT * FROM daily_challenge_log WHERE user_id=? AND date=?",
            (user_id, today)
        ).fetchone()

        # Pick a question seeded by date (consistent across users for same day)
        # Only draw from questions explicitly marked as daily challenge questions
        import hashlib
        seed = int(hashlib.md5(today.encode()).hexdigest(), 16) % 100000
        q = c.execute(
            "SELECT * FROM quiz_questions WHERE is_daily_challenge=1 "
            "ORDER BY (id * 6364136223846793005 + ?) LIMIT 1",
            (seed,)
        ).fetchone()
        # Fallback: if no challenge-flagged questions yet, pick from any question
        if not q:
            q = c.execute(
                "SELECT * FROM quiz_questions ORDER BY (id * 6364136223846793005 + ?) LIMIT 1",
                (seed,)
            ).fetchone()

        if not q:
            return None

        return {
            "question": dict(q),
            "already_done": done is not None,
            "correct": done["correct"] if done else None,
            "date": today,
        }

def mark_challenge_done(user_id: int, question_id: int, correct: bool, xp: int = 0):
    today = datetime.now().strftime("%Y-%m-%d")
    with get_conn() as c:
        c.execute("""
            INSERT OR IGNORE INTO daily_challenge_log
            (user_id, question_id, date, correct, xp_awarded)
            VALUES (?,?,?,?,?)
        """, (user_id, question_id, today, 1 if correct else 0, xp))

def get_challenge_streak(user_id: int) -> int:
    """Count consecutive days with a correct challenge answer."""
    with get_conn() as c:
        rows = c.execute("""
            SELECT date FROM daily_challenge_log
            WHERE user_id=? AND correct=1
            ORDER BY date DESC LIMIT 30
        """, (user_id,)).fetchall()
    if not rows:
        return 0
    from datetime import date, timedelta
    streak = 0
    today = date.today()
    for i, r in enumerate(rows):
        expected = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        if r["date"] == expected:
            streak += 1
        else:
            break
    return streak

# ──────────────────────────────────────────────────────────
#  LEADERBOARD
# ──────────────────────────────────────────────────────────
def _xp_to_level(xp: int) -> str:
    if xp < 100:  return "🐣 Newbie"
    if xp < 300:  return "📚 Student"
    if xp < 600:  return "🎓 Graduate"
    if xp < 1000: return "⚡ Scholar"
    if xp < 2000: return "🔥 Expert"
    return "🏆 Legend"

def get_leaderboard(limit: int = 10) -> list:
    """Leaderboard — includes user_id + first name for anonymisation in the API layer."""
    with get_conn() as c:
        rows = c.execute("""
            SELECT u.id AS user_id, u.name, us.xp, us.streak_days,
                   ROW_NUMBER() OVER (ORDER BY us.xp DESC) AS rank
            FROM user_stats us
            JOIN users u ON u.id = us.user_id
            ORDER BY us.xp DESC LIMIT ?
        """, (limit,)).fetchall()
        result = []
        for r in rows:
            xp = r["xp"] or 0
            result.append({
                "user_id":    r["user_id"],
                "name":       r["name"].split()[0],
                "xp":         xp,
                "level":      _xp_to_level(xp),
                "rank":       r["rank"],
                "streak_days": r["streak_days"] or 0,
            })
        return result

def get_user_rank(user_id: int) -> dict:
    with get_conn() as c:
        xp_row = c.execute("SELECT xp FROM user_stats WHERE user_id=?", (user_id,)).fetchone()
        my_xp  = (xp_row["xp"] or 0) if xp_row else 0
        rank_row = c.execute(
            "SELECT COUNT(*)+1 AS rank FROM user_stats WHERE xp > ?", (my_xp,)
        ).fetchone()
        rank = rank_row["rank"] if rank_row else None
        return {"rank": rank, "xp": my_xp, "level": _xp_to_level(my_xp)}

# ──────────────────────────────────────────────────────────
#  PAST PAPERS
# ──────────────────────────────────────────────────────────
def add_past_paper(module_id: int, title: str, url: str, year: int = None):
    with get_conn() as c:
        c.execute(
            "INSERT INTO past_papers (module_id, title, url, year) VALUES (?,?,?,?)",
            (module_id, title, url, year)
        )

def get_past_papers(module_code: str) -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute("""
            SELECT pp.*, m.code, m.name AS mod_name
            FROM past_papers pp
            JOIN modules m ON pp.module_id = m.id
            WHERE UPPER(m.code) = UPPER(?)
            ORDER BY pp.year DESC, pp.id DESC
        """, (module_code,)).fetchall()]

def get_all_past_papers() -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute("""
            SELECT pp.*, m.code, m.name AS mod_name
            FROM past_papers pp JOIN modules m ON pp.module_id = m.id
            ORDER BY m.code, pp.year DESC
        """).fetchall()]

def delete_past_paper(paper_id: int):
    with get_conn() as c:
        c.execute("DELETE FROM past_papers WHERE id=?", (paper_id,))

# ──────────────────────────────────────────────────────────
#  TIMETABLE CLASH DETECTOR
# ──────────────────────────────────────────────────────────
def get_timetable_clashes(user_id: int) -> list:
    """Find overlapping timetable slots for a user on the same day."""
    slots = get_user_timetable(user_id)
    clashes = []
    by_day = {}
    for s in slots:
        day = s["day"]
        if day not in by_day:
            by_day[day] = []
        by_day[day].append(s)

    for day, day_slots in by_day.items():
        for i in range(len(day_slots)):
            for j in range(i+1, len(day_slots)):
                a, b = day_slots[i], day_slots[j]
                # Convert HH:MM to minutes
                def to_min(t):
                    try:
                        h, m = str(t).split(":")[:2]
                        return int(h)*60 + int(m)
                    except Exception:
                        return 0
                a_start, a_end = to_min(a["start_time"]), to_min(a["end_time"])
                b_start, b_end = to_min(b["start_time"]), to_min(b["end_time"])
                if a_start < b_end and b_start < a_end:
                    clashes.append({
                        "day": day,
                        "slot_a": dict(a),
                        "slot_b": dict(b),
                    })
    return clashes

# ──────────────────────────────────────────────────────────
#  ADMIN: EXPORT USERS CSV
# ──────────────────────────────────────────────────────────
def get_users_csv_rows() -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute("""
            SELECT u.id, u.name, u.student_id, u.email, u.year_of_study,
                   c.name AS course, c.code AS course_code,
                   COALESCE(u.created_at, '') AS joined,
                   COALESCE(us.xp, 0) AS xp,
                   COALESCE(us.streak_days, 0) AS streak,
                   COALESCE(us.total_messages, 0) AS messages,
                   COALESCE(us.last_active_date, '') AS last_active
            FROM users u
            LEFT JOIN courses c ON c.id = u.course_id
            LEFT JOIN user_stats us ON us.user_id = u.id
            ORDER BY u.id
        """).fetchall()]

# ──────────────────────────────────────────────────────────
#  APP SETTINGS (persistent key/value store — email config, etc.)
# ──────────────────────────────────────────────────────────
def get_app_setting(key: str, default: str = "") -> str:
    with get_conn() as c:
        row = c.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

def set_app_setting(key: str, value: str):
    with get_conn() as c:
        c.execute(
            "INSERT INTO app_settings (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value)
        )

def get_all_app_settings() -> dict:
    with get_conn() as c:
        rows = c.execute("SELECT key, value FROM app_settings").fetchall()
        return {r["key"]: r["value"] for r in rows}

# ──────────────────────────────────────────────────────────
#  ADMIN ACCOUNTS (individual logins, replaces shared password)
# ──────────────────────────────────────────────────────────
def init_admin_account(username: str = "admin", password: str = "akosotto_admin_2025"):
    """Create the default admin account if none exists."""
    with get_conn() as c:
        existing = c.execute("SELECT id FROM admin_accounts LIMIT 1").fetchone()
        if existing:
            return  # already seeded
        salt = secrets.token_hex(16)
        pw   = _hash(password, salt)
        c.execute(
            "INSERT OR IGNORE INTO admin_accounts (username, password_hash, salt) VALUES (?,?,?)",
            (username, pw, salt)
        )

def verify_admin(username: str, password: str) -> bool:
    with get_conn() as c:
        row = c.execute(
            "SELECT password_hash, salt FROM admin_accounts WHERE username=?", (username,)
        ).fetchone()
    if not row:
        return False
    return _hash(password, row["salt"]) == row["password_hash"]

def admin_login_success(username: str):
    """Update last_login timestamp for admin."""
    with get_conn() as c:
        c.execute("UPDATE admin_accounts SET last_login=datetime('now') WHERE username=?", (username,))

def get_all_admin_accounts() -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT id, username, role, created_at, last_login FROM admin_accounts ORDER BY id"
        ).fetchall()]

def create_admin_account(username: str, password: str, role: str = "admin") -> tuple:
    """Create a new admin account. Returns (ok, message)."""
    if not username or not password:
        return False, "Username and password required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    salt = secrets.token_hex(16)
    pw   = _hash(password, salt)
    try:
        with get_conn() as c:
            c.execute(
                "INSERT INTO admin_accounts (username, password_hash, salt, role) VALUES (?,?,?,?)",
                (username.strip(), pw, salt, role)
            )
        return True, f"Admin '{username}' created."
    except sqlite3.IntegrityError:
        return False, "Username already exists."

def delete_admin_account(admin_id: int, requesting_username: str) -> tuple:
    """Delete an admin account (cannot delete yourself)."""
    with get_conn() as c:
        row = c.execute("SELECT username FROM admin_accounts WHERE id=?", (admin_id,)).fetchone()
        if not row:
            return False, "Admin not found."
        if row["username"] == requesting_username:
            return False, "You cannot delete your own account."
        count = c.execute("SELECT COUNT(*) FROM admin_accounts").fetchone()[0]
        if count <= 1:
            return False, "Cannot delete the last admin account."
        c.execute("DELETE FROM admin_accounts WHERE id=?", (admin_id,))
    return True, "Admin account deleted."

def update_admin_password(admin_id: int, new_password: str) -> tuple:
    if len(new_password) < 6:
        return False, "Password must be at least 6 characters."
    salt = secrets.token_hex(16)
    pw   = _hash(new_password, salt)
    with get_conn() as c:
        c.execute("UPDATE admin_accounts SET password_hash=?, salt=? WHERE id=?", (pw, salt, admin_id))
    return True, "Password updated."

# ──────────────────────────────────────────────────────────
#  ADMIN AUDIT LOG
# ──────────────────────────────────────────────────────────
def log_admin_action(admin_user: str, action: str, target: str = "", detail: str = ""):
    with get_conn() as c:
        c.execute(
            "INSERT INTO admin_audit_log (admin_user, action, target, detail) VALUES (?,?,?,?)",
            (admin_user, action, target, detail)
        )

def get_admin_audit_log(limit: int = 50) -> list:
    with get_conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM admin_audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()]

# ──────────────────────────────────────────────────────────
#  PERSONAL MODULE LIST (student-curated)
# ──────────────────────────────────────────────────────────
def add_user_module(user_id: int, module_code: str) -> tuple:
    """
    Add a module to the student's personal list.
    Resolves module name from the modules table if available.
    Returns (ok, message, module_dict).
    """
    code = module_code.strip().upper()
    if not code:
        return False, "Module code required.", None
    # Resolve name from DB
    mod_row = None
    with get_conn() as c:
        mod_row = c.execute(
            "SELECT id, code, name, level, credits, semester FROM modules WHERE UPPER(code)=?",
            (code,)
        ).fetchone()
    mod_name = mod_row["name"] if mod_row else ""
    try:
        with get_conn() as c:
            c.execute(
                "INSERT OR IGNORE INTO user_modules (user_id, module_code, module_name) VALUES (?,?,?)",
                (user_id, code, mod_name)
            )
        result = {
            "code": code,
            "name": mod_name,
            "in_db": mod_row is not None,
            "level": mod_row["level"] if mod_row else None,
            "credits": mod_row["credits"] if mod_row else None,
            "semester": mod_row["semester"] if mod_row else None,
        }
        return True, f"Module {code} added.", result
    except Exception as e:
        return False, str(e), None


def get_personal_modules(user_id: int) -> list:
    """
    Return the student's personal module list.
    Enriches with live data from the modules table where available.
    Returns list of dicts: {code, name, level, credits, semester, in_db, added_at}
    """
    with get_conn() as c:
        rows = c.execute(
            "SELECT um.id, um.module_code, um.module_name, um.added_at,"
            "       m.level, m.credits, m.semester, m.description,"
            "       CASE WHEN m.id IS NOT NULL THEN 1 ELSE 0 END AS in_db"
            " FROM user_modules um"
            " LEFT JOIN modules m ON UPPER(m.code) = um.module_code"
            " WHERE um.user_id = ?"
            " ORDER BY um.added_at ASC",
            (user_id,)
        ).fetchall()
    result = []
    for r in rows:
        result.append({
            "code":     r["module_code"],
            "name":     r["module_name"] or r["module_code"],
            "level":    r["level"],
            "credits":  r["credits"],
            "semester": r["semester"],
            "in_db":    bool(r["in_db"]),
            "added_at": r["added_at"],
        })
    return result


def remove_user_module(user_id: int, module_code: str) -> bool:
    """Remove a module from the student's personal list."""
    code = module_code.strip().upper()
    with get_conn() as c:
        cur = c.execute(
            "DELETE FROM user_modules WHERE user_id=? AND module_code=?",
            (user_id, code)
        )
        return cur.rowcount > 0


# ──────────────────────────────────────────────────────────
#  GDPR: EMAIL CONSENT + USER DATA EXPORT
# ──────────────────────────────────────────────────────────
def set_email_consent(user_id: int, consent: bool):
    with get_conn() as c:
        c.execute("UPDATE users SET email_consent=? WHERE id=?", (1 if consent else 0, user_id))

# ──────────────────────────────────────────────────────────
#  ACTIVE QUIZ STORAGE (server-side, avoids 4 KB cookie limit)
# ──────────────────────────────────────────────────────────
def save_active_quiz(user_id: int, session_key: str, questions: list):
    """Persist quiz questions to DB for logged-in users (replaces session cookie storage)."""
    import json as _json
    with get_conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO active_quiz (user_id, session_key, questions_json) VALUES (?,?,?)",
            (user_id, session_key, _json.dumps(questions))
        )

def get_active_quiz_questions(user_id: int, session_key: str) -> list:
    """Retrieve quiz questions from DB. Returns [] if not found."""
    import json as _json
    with get_conn() as c:
        row = c.execute(
            "SELECT questions_json FROM active_quiz WHERE user_id=? AND session_key=?",
            (user_id, session_key)
        ).fetchone()
    return _json.loads(row["questions_json"]) if row else []

def clear_active_quiz(user_id: int, session_key: str):
    """Delete a completed/abandoned quiz from DB."""
    with get_conn() as c:
        c.execute(
            "DELETE FROM active_quiz WHERE user_id=? AND session_key=?",
            (user_id, session_key)
        )

# ──────────────────────────────────────────────────────────
#  EXTRACTED DEADLINES (from uploaded documents via GPT)
# ──────────────────────────────────────────────────────────
def save_extracted_deadlines(user_id: int, doc_id: int, items: list):
    """
    Persist a list of extracted deadline/info items for a document.
    Each item is a dict with keys: title, due_date, description,
    module_code, leader_name, leader_email.
    Clears existing rows for this doc first (idempotent on re-upload).
    """
    with get_conn() as c:
        c.execute(
            "DELETE FROM user_extracted_deadlines WHERE user_id=? AND doc_id=?",
            (user_id, doc_id)
        )
        for item in items:
            c.execute(
                """INSERT INTO user_extracted_deadlines
                   (user_id, doc_id, module_code, title, due_date, description, leader_name, leader_email)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    user_id,
                    doc_id,
                    (item.get("module_code") or "").strip().upper()[:20],
                    (item.get("title") or "Deadline")[:200],
                    (item.get("due_date") or "")[:50],
                    (item.get("description") or "")[:500],
                    (item.get("leader_name") or "")[:100],
                    (item.get("leader_email") or "")[:100],
                )
            )


def get_user_extracted_deadlines(user_id: int, module_code: str = None) -> list:
    """
    Return extracted deadlines for a user, optionally filtered by module_code.
    Returns list of dicts.
    """
    q = ("SELECT ued.*, ud.filename "
         "FROM user_extracted_deadlines ued "
         "LEFT JOIN user_documents ud ON ud.id = ued.doc_id "
         "WHERE ued.user_id=?")
    p = [user_id]
    if module_code:
        q += " AND (UPPER(ued.module_code)=? OR ued.module_code='')"
        p.append(module_code.strip().upper())
    q += " ORDER BY ued.due_date ASC, ued.created_at DESC"
    with get_conn() as c:
        return [dict(r) for r in c.execute(q, p).fetchall()]

def get_user_data_export(user_id: int) -> dict:
    """Collect all personal data for a user (GDPR Article 15/20 right of access)."""
    with get_conn() as c:
        user = c.execute(
            "SELECT id, name, student_id, email, year_of_study, created_at, last_login, email_consent FROM users WHERE id=?",
            (user_id,)
        ).fetchone()
        if not user:
            return {}
        user = dict(user)

        stats = c.execute(
            "SELECT xp, streak_days, longest_streak, total_quizzes, correct_answers, total_messages FROM user_stats WHERE user_id=?",
            (user_id,)
        ).fetchone()
        user["stats"] = dict(stats) if stats else {}

        grades = [dict(r) for r in c.execute(
            "SELECT module_code, module_name, assessment, mark, weight, created_at FROM user_grades WHERE user_id=? ORDER BY created_at",
            (user_id,)
        ).fetchall()]
        user["grades"] = grades

        quiz_history = [dict(r) for r in c.execute(
            "SELECT m.code AS module, qr.score, qr.total, qr.pct, qr.difficulty, qr.timestamp FROM quiz_results qr LEFT JOIN modules m ON m.id=qr.module_id WHERE qr.user_id=? ORDER BY qr.timestamp DESC LIMIT 100",
            (user_id,)
        ).fetchall()]
        user["quiz_history"] = quiz_history

        chat_count = c.execute(
            "SELECT COUNT(*) FROM chat_history WHERE user_id=?", (user_id,)
        ).fetchone()[0]
        user["total_chat_messages_stored"] = chat_count

        docs = [dict(r) for r in c.execute(
            "SELECT filename, file_type, char_count, created_at FROM user_documents WHERE user_id=?",
            (user_id,)
        ).fetchall()]
        user["uploaded_documents"] = docs

    return user
