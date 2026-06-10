"""
Akosotto — Flask App
CSY2088 Group Project (AI) | 2025-26
Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath · Mohammed Badru Zhaman · Muhammad Huzaifa Shafique
"""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response, abort
from database import (
    init_db, register_user, login_user, get_user,
    update_user_profile, save_user_timetable, get_user_timetable,
    has_timetable, get_upcoming_reminders, dismiss_reminder,
    get_all_courses, get_conn,
    get_chat_history, get_chat_sessions,
    delete_chat_message, clear_chat_history,
    save_document, get_documents, delete_document, get_module_by_code,
    update_document_summary,
    needs_onboarding, mark_onboarding_done, get_semester_label,
    get_modules_for_user,
    add_user_module, get_personal_modules, remove_user_module,
    get_user_stats, award_xp, update_streak, daily_card_needed,
    mark_daily_card_seen, get_memory_notes,
    update_timetable_lecturer,
    add_grade, get_grades, delete_grade, get_grade_summary,
    get_admin_stats, get_quiz_history_by_module,
    delete_user, get_all_users,
    get_active_announcement, set_announcement, clear_announcement,
    get_todays_challenge, mark_challenge_done, get_challenge_streak,
    get_leaderboard, get_user_rank,
    add_past_paper, get_past_papers, get_all_past_papers, delete_past_paper,
    get_timetable_clashes,
    save_memory_note, clear_memory_notes,
    get_users_csv_rows,
    # GDPR / admin account additions
    init_admin_account, verify_admin, admin_login_success,
    log_admin_action, get_admin_audit_log,
    set_email_consent, get_user_data_export,
    # App settings + admin management
    get_app_setting, set_app_setting,
    get_all_admin_accounts, create_admin_account,
    delete_admin_account, update_admin_password,
    get_timetable_entry, update_module_leader_if_empty,
    save_extracted_deadlines, get_user_extracted_deadlines,
)
import csv, io, hmac, hashlib
from chatbot import respond
from ics_parser import parse_ics, parse_manual_timetable
from doc_parser import extract_text, summarise_document, extract_info_from_doc
import os, json, traceback, uuid, tempfile, time, secrets
from datetime import timedelta
from collections import defaultdict
from threading import Lock

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY","uon_buddy_csy2088_dev_2025")

# ── Fix 1: Max upload size — 15 MB ────────────────────────
app.config['MAX_CONTENT_LENGTH'] = 15 * 1024 * 1024

# ── Fix 2: Session timeout — 2 hours ──────────────────────
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

@app.before_request
def make_session_permanent():
    session.permanent = True

# Start email scheduler (daemon thread, safe to call multiple times)
# use_reloader=False or werkzeug detection prevents double-thread in debug mode
import os as _os
_WERKZEUG_RUN_MAIN = _os.environ.get("WERKZEUG_RUN_MAIN")
if _WERKZEUG_RUN_MAIN == "true" or not app.debug:
    try:
        import scheduler as _sched
        _sched.start()
    except Exception:
        pass

# ── Unsubscribe token helpers (HMAC — no DB needed) ───────
def _unsub_token(user_id: int) -> str:
    key = app.secret_key.encode()
    msg = f"unsub:{user_id}".encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()[:32]

def _verify_unsub_token(user_id: int, token: str) -> bool:
    return hmac.compare_digest(_unsub_token(user_id), token)

# ── Fix 3: Simple in-memory rate limiter ──────────────────
_rate_store = defaultdict(list)
_rate_lock  = Lock()

def _rate_limit(key: str, max_calls: int, window_secs: int) -> bool:
    """Return True if the request is allowed, False if rate-limited."""
    now = time.time()
    with _rate_lock:
        calls = _rate_store[key]
        # Drop timestamps outside the window
        _rate_store[key] = [t for t in calls if now - t < window_secs]
        if len(_rate_store[key]) >= max_calls:
            return False
        _rate_store[key].append(now)
        return True

def rate_check(max_calls: int, window_secs: int):
    """Per-IP rate limit helper. Call at the top of a route."""
    ip  = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    key = f"{request.endpoint}:{ip}"
    if not _rate_limit(key, max_calls, window_secs):
        return jsonify({"ok": False, "error": "Too many requests — slow down and try again shortly."}), 429
    return None

# ── Fix 4: CSRF token helpers ─────────────────────────────
def _get_csrf_token() -> str:
    """Return (creating if needed) a CSRF token stored in the user's session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]

def _verify_csrf():
    """Raise 403 if the incoming request's CSRF token doesn't match the session token."""
    token = (request.form.get("csrf_token")
             or request.headers.get("X-CSRF-Token")
             or (request.get_json(silent=True) or {}).get("csrf_token"))
    if not token or token != session.get("csrf_token"):
        abort(403)

# ── Inject CSRF token into every template ─────────────────
@app.context_processor
def inject_csrf():
    return {"csrf_token": _get_csrf_token()}

# ── Error handlers ────────────────────────────────────────
@app.errorhandler(413)
def too_large(e):
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({"ok": False, "error": "File too large. Maximum size is 15 MB."}), 413
    return render_template("error.html", code=413, emoji="📦",
        title="File too large",
        message="Maximum upload size is 15 MB. Please try a smaller file."), 413

@app.errorhandler(429)
def rate_limited(e):
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({"ok": False, "error": "Too many requests — please slow down."}), 429
    return render_template("error.html", code=429, emoji="🚦",
        title="Too many requests",
        message="Slow down! You're sending requests too fast. Wait a moment and try again."), 429

@app.errorhandler(403)
def forbidden(e):
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({"ok": False, "error": "Request blocked (invalid or missing security token)."}), 403
    return render_template("error.html", code=403, emoji="🔒",
        title="Access denied",
        message="You don't have permission to access this page. Make sure you're logged in."), 403

@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({"ok": False, "error": "Endpoint not found."}), 404
    return render_template("error.html", code=404, emoji="🔍",
        title="Page not found",
        message="That page doesn't exist. It may have moved or you may have mistyped the URL."), 404

@app.errorhandler(500)
def server_error(e):
    if request.path.startswith('/api/'):
        return jsonify({"ok": False, "error": "Internal server error."}), 500
    return render_template("error.html", code=500, emoji="⚠️",
        title="Something went wrong",
        message="An unexpected error occurred on the server. Check the terminal for details and try again."), 500

# ────────────────────────────────────────────
#  HELPERS
# ────────────────────────────────────────────
def current_user():
    uid = session.get("user_id")
    if not uid: return None
    u = get_user(uid)
    return dict(u) if u else None

def init_chat_session(new=False):
    if "chat" not in session or new:
        session["chat"] = {
            "mood":"neutral","quiz_active":False,"quiz_questions":[],
            "quiz_index":0,"quiz_score":0,"quiz_module":"",
            "quiz_module_id":None,"quiz_difficulty":None,"game_mode":False,
            "history":[], "session_id": str(uuid.uuid4())
        }

# ────────────────────────────────────────────
#  LANDING / AUTH
# ────────────────────────────────────────────
@app.route("/")
def index():
    if current_user():
        return redirect(url_for("chat_page"))
    return render_template("landing.html")

@app.route("/guest")
def guest():
    session.clear()
    session["mode"] = "guest"
    init_chat_session()
    return redirect(url_for("chat_page"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        # Rate limit: 10 login attempts per IP per minute
        err = rate_check(10, 60)
        if err: return err
        d = request.get_json() or request.form
        user, msg = login_user(d.get("student_id",""), d.get("password",""))
        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["mode"]    = "login"
            init_chat_session()
            # Streak + XP on login
            streak_info = update_streak(user["id"])
            xp_info     = award_xp(user["id"], "login")
            return jsonify({
                "ok": True, "name": user["name"],
                "streak": streak_info, "xp": xp_info,
            })
        return jsonify({"ok": False, "error": msg}), 401
    return render_template("login.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        # Rate limit: 5 registrations per IP per 10 minutes
        err = rate_check(5, 600)
        if err: return err
        d = request.get_json() or request.form
        email_consent = str(d.get("email_consent","true")).lower() not in ("false","0","no")
        ok, msg = register_user(
            d.get("student_id",""), d.get("name",""),
            d.get("email",""),      d.get("password",""),
            d.get("course_id") or None, int(d.get("year",1)),
            email_consent=email_consent,
        )
        if ok:
            # Auto-login after register
            user, _ = login_user(d.get("student_id"), d.get("password"))
            if user:
                session.clear(); session["user_id"] = user["id"]; session["mode"] = "login"
                init_chat_session()
        return jsonify({"ok": ok, "message": msg})
    courses = [dict(c) for c in get_all_courses()]
    return render_template("register.html", courses=courses)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/chat")
def chat_page():
    try:
        init_chat_session()
        user = current_user()
        mode = session.get("mode","guest")
        reminders = []
        onboard = {"needed": False, "semester": "", "has_timetable": False, "has_docs": False}
        if user:
            reminders = [dict(r) for r in get_upcoming_reminders(user["id"],14)]
            onboard   = needs_onboarding(user["id"])
        courses = [dict(c) for c in get_all_courses()]
        return render_template("chat.html", user=user, mode=mode,
                               reminders=reminders, courses=courses,
                               has_timetable=has_timetable(user["id"]) if user else False,
                               onboard=onboard)
    except Exception as e:
        tb = traceback.format_exc()
        print(f"\n❌ /chat ERROR:\n{tb}")
        return f"<h2>Server Error</h2><pre>{tb}</pre><p><a href='/'>Go back</a></p>", 500

# ────────────────────────────────────────────
#  CHAT API
# ────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def api_chat():
    # Rate limit: 60 messages per IP per minute
    err = rate_check(60, 60)
    if err: return err
    try:
        init_chat_session()
        data = request.get_json()
        if not data:
            return jsonify({"error":"No JSON body"}), 400
        msg  = (data.get("message","") or "").strip()
        if not msg: return jsonify({"error":"Empty"}), 400
        user = current_user()
        chat_s = session.get("chat",{})
        chat_session_id = chat_s.get("session_id")
        result = respond(msg, chat_s, user, chat_session_id)
        session["chat"] = chat_s
        session.modified = True
        # Award XP for chatting
        if user:
            xp = award_xp(user["id"], "chat_message")
            result["xp_event"] = xp
        return jsonify(result)
    except Exception as e:
        tb = traceback.format_exc()
        print(f"\n❌ /api/chat ERROR:\n{tb}")
        return jsonify({
            "message": f"⚠️ Server error: {str(e)}\n\nCheck the terminal window for details.",
            "type": "error", "quiz_data": None, "mood": "neutral"
        }), 500

@app.route("/api/reset", methods=["POST"])
def api_reset():
    """Reset current conversation state (keeps history in DB)."""
    session["chat"] = {
        "mood":"neutral","quiz_active":False,"quiz_questions":[],
        "quiz_index":0,"quiz_score":0,"quiz_module":"",
        "quiz_module_id":None,"quiz_difficulty":None,"game_mode":False,
        "history":[], "session_id": str(uuid.uuid4())
    }
    return jsonify({"ok":True})

@app.route("/api/new_chat", methods=["POST"])
def new_chat():
    """Start a brand-new conversation session."""
    init_chat_session(new=True)
    return jsonify({"ok": True, "session_id": session["chat"]["session_id"]})

# ────────────────────────────────────────────
#  TIMETABLE UPLOAD (login only)
# ────────────────────────────────────────────
@app.route("/api/timetable/upload", methods=["POST"])
def upload_timetable():
    _verify_csrf()
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401

    semester = request.form.get("semester","current")

    def _auto_add_modules_from_events(uid, events):
        """Extract module codes from timetable events and add to user_modules."""
        codes = set()
        for ev in events:
            # Codes captured by ics_parser from raw summary
            for c in ev.get("_codes", []):
                codes.add(c.upper())
        for code in codes:
            try:
                add_user_module(uid, code)
            except Exception:
                pass

    # .ics file
    if "ics_file" in request.files:
        f = request.files["ics_file"]
        if f.filename.endswith(".ics"):
            content = f.read().decode("utf-8", errors="replace")
            events = parse_ics(content)
            if events:
                count = save_user_timetable(user["id"], events, semester)
                _auto_add_modules_from_events(user["id"], events)
                # Return saved rows with IDs so frontend can prompt for lecturers
                rows = [dict(r) for r in get_user_timetable(user["id"])]
                return jsonify({"ok":True,"count":count,
                                "message":f"✅ Imported {count} sessions from your timetable!",
                                "events": rows})
            return jsonify({"ok":False,"error":"No events found. Make sure this is a UON timetable .ics file."})
        return jsonify({"ok":False,"error":"Please upload a .ics file."})

    # Manual text
    text = request.form.get("manual_text","").strip()
    if text:
        events = parse_manual_timetable(text)
        if events:
            count = save_user_timetable(user["id"], events, semester)
            _auto_add_modules_from_events(user["id"], events)
            rows = [dict(r) for r in get_user_timetable(user["id"])]
            return jsonify({"ok":True,"count":count,
                            "message":f"✅ Saved {count} sessions manually.",
                            "events": rows})
        return jsonify({"ok":False,"error":"Could not parse your timetable. Use format: Monday 09:00-10:00 CSY2088 Lecture"})

    return jsonify({"ok":False,"error":"No file or text provided."})

@app.route("/api/timetable/subscribe", methods=["POST"])
def subscribe_timetable():
    """Fetch a NILE calendar feed URL directly and import the timetable."""
    _verify_csrf()
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401
    data = request.get_json(silent=True) or {}
    feed_url = (data.get("url") or "").strip()
    semester  = data.get("semester", "current")
    if not feed_url:
        return jsonify({"ok":False,"error":"No URL provided."})
    # Only allow NILE calendar feeds for safety
    import re as _re
    if not _re.match(r"https://nile\.northampton\.ac\.uk/webapps/calendar/calendarFeed/[a-f0-9]+/learn\.ics", feed_url):
        return jsonify({"ok":False,"error":"Only NILE calendar feed URLs are accepted (nile.northampton.ac.uk/webapps/calendar/calendarFeed/.../learn.ics)."})
    try:
        import urllib.request as _ur
        req = _ur.Request(feed_url, headers={"User-Agent": "Akosotto/1.0"})
        with _ur.urlopen(req, timeout=10) as resp:
            content = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return jsonify({"ok":False,"error":f"Could not fetch your NILE calendar: {e}"})
    from ics_parser import parse_ics
    events = parse_ics(content)
    if not events:
        return jsonify({"ok":False,"error":"No timetable events found in the feed. Make sure the URL is your NILE calendar feed."})
    # Save feed URL against user for future re-syncs
    try:
        with get_conn() as _c:
            _c.execute("ALTER TABLE users ADD COLUMN nile_feed_url TEXT")
    except Exception:
        pass
    with get_conn() as _c:
        _c.execute("UPDATE users SET nile_feed_url=? WHERE id=?", (feed_url, user["id"]))
    count = save_user_timetable(user["id"], events, semester)
    # Auto-add modules
    codes = set()
    for ev in events:
        for c in ev.get("_codes", []):
            codes.add(c.upper())
    for code in codes:
        try: add_user_module(user["id"], code)
        except Exception: pass
    rows = [dict(r) for r in get_user_timetable(user["id"])]
    return jsonify({"ok":True,"count":count,
                    "message":f"✅ Synced {count} sessions from your NILE calendar feed!",
                    "events": rows})

@app.route("/api/timetable/resync", methods=["POST"])
def resync_timetable():
    """Re-fetch the stored NILE feed URL and refresh the timetable."""
    _verify_csrf()
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401
    with get_conn() as _c:
        row = _c.execute("SELECT nile_feed_url FROM users WHERE id=?", (user["id"],)).fetchone()
    feed_url = row["nile_feed_url"] if row and row["nile_feed_url"] else None
    if not feed_url:
        return jsonify({"ok":False,"error":"No NILE feed URL saved. Please subscribe first."})
    try:
        import urllib.request as _ur
        req = _ur.Request(feed_url, headers={"User-Agent": "Akosotto/1.0"})
        with _ur.urlopen(req, timeout=10) as resp:
            content = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return jsonify({"ok":False,"error":f"Could not reach your NILE calendar: {e}"})
    from ics_parser import parse_ics
    events = parse_ics(content)
    if not events:
        return jsonify({"ok":False,"error":"Feed returned no events."})
    count = save_user_timetable(user["id"], events, "current")
    return jsonify({"ok":True,"count":count,
                    "message":f"✅ Re-synced {count} sessions from NILE."})

@app.route("/api/timetable", methods=["GET"])
def get_timetable():
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401
    day = request.args.get("day")
    sem_param = (request.args.get("semester") or request.args.get("sem", "")).strip()
    # Determine active semester to filter (unless caller requests 'all')
    if sem_param.lower() == "all":
        semester = None
    elif sem_param in ("S1", "S2"):
        semester = sem_param
    else:
        # Auto-detect: use S1/S2 based on calendar month if the user has tagged rows
        from database import get_semester_label as _gsl
        _label = _gsl()
        _auto_sem = "S2" if _label.endswith("S2") else ("S1" if _label.endswith("S1") else None)
        # Only apply the filter if the user actually has rows tagged with S1/S2
        if _auto_sem:
            with get_conn() as _c:
                _tagged = _c.execute(
                    "SELECT COUNT(*) FROM user_timetable WHERE user_id=? AND semester=?",
                    (user["id"], _auto_sem)
                ).fetchone()[0]
            semester = _auto_sem if _tagged > 0 else None
        else:
            semester = None
    rows = get_user_timetable(user["id"], day, semester=semester)
    # Graceful fallback: if filtered result is empty, return all (user may not have used semester picker)
    if not rows and semester:
        rows = get_user_timetable(user["id"], day)
    return jsonify({"ok":True,"events":[dict(r) for r in rows]})

@app.route("/api/timetable", methods=["DELETE"])
def delete_timetable():
    user = current_user()
    if not user: return jsonify({"ok":False}), 401
    with get_conn() as c:
        c.execute("DELETE FROM user_timetable WHERE user_id=?", (user["id"],))
    return jsonify({"ok":True})

@app.route("/api/timetable/lecturer", methods=["POST"])
def save_timetable_lecturers():
    """Save optional lecturer names for timetable entries.
    Body: { lecturers: [{id: <entry_id>, lecturer: "Dr. Smith"}, ...] }
    Also propagates to modules.leader_name when currently empty.
    """
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401
    data = request.get_json(silent=True) or {}
    updates = data.get("lecturers", [])
    updated = 0
    for item in updates:
        entry_id = item.get("id")
        lecturer = item.get("lecturer","").strip()
        if not entry_id or not lecturer:
            continue
        update_timetable_lecturer(user["id"], entry_id, lecturer)
        updated += 1
        # ── Propagate to modules.leader_name if currently empty ──────────
        try:
            entry = get_timetable_entry(user["id"], entry_id)
            if entry:
                import re as _re
                codes = _re.findall(r'\b([A-Z]{2,4}\d{4})\b', entry["summary"].upper())
                for code in codes:
                    update_module_leader_if_empty(code, lecturer)
        except Exception:
            pass  # never fail the main update over this
    return jsonify({"ok": True, "updated": updated})

@app.route("/api/timetable/semester", methods=["POST"])
def save_timetable_semesters():
    """Assign semester labels (S1/S2) to timetable entries by module summary.
    Body: { updates: [{summary: "CSY2088 Lecture", sem: "S1"}, ...] }
    """
    user = current_user()
    if not user: return jsonify({"ok":False,"error":"Login required"}), 401
    data = request.get_json(silent=True) or {}
    updates = data.get("updates", [])
    updated = 0
    with get_conn() as c:
        for item in updates:
            summary = item.get("summary","").strip()
            sem = item.get("sem","S1").strip()
            if summary and sem in ("S1","S2"):
                c.execute(
                    "UPDATE user_timetable SET semester=? WHERE user_id=? AND summary=?",
                    (sem, user["id"], summary)
                )
                updated += 1
    return jsonify({"ok": True, "updated": updated})

# ────────────────────────────────────────────
#  REMINDERS
# ────────────────────────────────────────────
@app.route("/api/reminders/dismiss", methods=["POST"])
def dismiss():
    user = current_user()
    if not user: return jsonify({"ok":False}), 401
    d = request.get_json()
    dismiss_reminder(user["id"], d.get("deadline_id"))
    return jsonify({"ok":True})

# ────────────────────────────────────────────
#  PROFILE UPDATE
# ────────────────────────────────────────────
@app.route("/api/profile", methods=["POST"])
def update_profile():
    user = current_user()
    if not user: return jsonify({"ok":False}), 401
    d = request.get_json()
    update_user_profile(user["id"], d.get("course_id"), d.get("year",1))
    return jsonify({"ok":True})

# ────────────────────────────────────────────
#  DOCUMENT UPLOAD (login only)
# ────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".txt"}
MAX_FILE_SIZE_MB = 10

@app.route("/api/docs/upload", methods=["POST"])
def upload_document():
    _verify_csrf()
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401

    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify({"ok": False, "error": "No file provided."})

    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"ok": False, "error": f"Unsupported file type. Allowed: PDF, DOCX, PPTX, TXT."})

    # Check size
    f.seek(0, 2); size_mb = f.tell() / (1024*1024); f.seek(0)
    if size_mb > MAX_FILE_SIZE_MB:
        return jsonify({"ok": False, "error": f"File too large ({size_mb:.1f} MB). Max {MAX_FILE_SIZE_MB} MB."})

    # Optional module association
    module_code = (request.form.get("module_code") or "").strip().upper()
    module_id = None
    if module_code:
        mod = get_module_by_code(module_code)
        if mod:
            module_id = mod["id"]

    # Save to temp file, extract text
    tmp_path = None
    try:
        suffix = ext
        # Use mkstemp so the file descriptor is closed before f.save() writes to it.
        # NamedTemporaryFile keeps the file open inside the `with` block, which causes
        # a PermissionError on Windows when f.save() tries to open the same path.
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        os.close(tmp_fd)   # close fd immediately — f.save() will reopen it
        f.save(tmp_path)

        content_text = extract_text(tmp_path, f.filename)

        # Detect extraction errors: they always start with one of these specific prefixes
        _ERR_PREFIXES = (
            "[Text extraction failed",
            "[DOCX extraction requires",
            "[PPTX extraction requires",
            "[Could not extract text",
        )
        if not content_text or any(content_text.startswith(p) for p in _ERR_PREFIXES):
            return jsonify({"ok": False, "error": content_text or "Could not read text from this file."})

        doc_id = save_document(user["id"], module_id, f.filename, ext.lstrip("."), content_text)
        award_xp(user["id"], "file_upload")
        word_count = len(content_text.split())
        mod_note = f" (linked to {module_code})" if module_id else ""

        # Summarise in the background (one-time GPT call — cheap, saves tokens on every future query)
        summary = summarise_document(content_text, f.filename)
        if summary:
            update_document_summary(doc_id, summary)
            sum_note = " Summary generated ✅"
        else:
            sum_note = " (Add an OpenAI key to enable smart summarisation)"

        # Extract structured info: deadlines, module leader — store persistently
        extracted = extract_info_from_doc(content_text, f.filename)
        deadline_count = 0
        if extracted:
            save_extracted_deadlines(user["id"], doc_id, extracted)
            deadline_count = sum(1 for x in extracted if x.get("title") and x.get("due_date"))
            # Propagate leader info to global modules table if field is currently empty
            import re as _re2
            for item in extracted:
                _lname  = (item.get("leader_name") or "").strip()
                _lemail = (item.get("leader_email") or "").strip()
                _mcode  = (item.get("module_code") or "").strip().upper()
                if _lname:
                    # Use the module code from the item, or fall back to the
                    # code extracted from the filename (e.g. "CSY2088_brief.pdf")
                    if not _mcode:
                        _codes = _re2.findall(r'\b([A-Z]{2,4}\d{4})\b', f.filename.upper())
                        _mcode = _codes[0] if _codes else ""
                    if _mcode:
                        update_module_leader_if_empty(_mcode, _lname, _lemail)

        extract_note = f"\n📋 {deadline_count} deadline(s) extracted!" if deadline_count else ""

        return jsonify({
            "ok": True,
            "doc_id": doc_id,
            "message": (f"✅ **{f.filename}** uploaded!{mod_note}\n"
                        f"~{word_count:,} words extracted.{sum_note}{extract_note}\n\n"
                        f"Ask me anything about this document!"),
            "word_count": word_count,
            "summarised": bool(summary)
        })
    except Exception as e:
        tb = traceback.format_exc()
        print(f"\n❌ /api/docs/upload ERROR:\n{tb}")
        return jsonify({"ok": False, "error": f"Upload failed: {str(e)}"})
    finally:
        # Always clean up the temp file, even if save/extraction failed
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

@app.route("/api/docs", methods=["GET"])
def list_documents():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    module_id = request.args.get("module_id", type=int)
    docs = get_documents(user["id"], module_id)
    return jsonify({"ok": True, "docs": docs})

@app.route("/api/docs/<int:doc_id>", methods=["DELETE"])
def remove_document(doc_id):
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    delete_document(doc_id, user["id"])
    return jsonify({"ok": True})

# ────────────────────────────────────────────
#  GRADE TRACKER
# ────────────────────────────────────────────
@app.route("/api/grades", methods=["GET"])
def api_grades():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    summary = get_grade_summary(user["id"])
    return jsonify({"ok": True, "summary": summary, "grades": get_grades(user["id"])})

@app.route("/api/grades", methods=["POST"])
def api_add_grade():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    d = request.get_json(silent=True) or {}
    code   = (d.get("module_code") or "").strip().upper()
    name   = (d.get("module_name") or "").strip()
    assess = (d.get("assessment") or "").strip()
    try:   mark = float(d.get("mark", 0))
    except: return jsonify({"ok": False, "error": "Invalid mark"}), 400
    try:   weight = float(d.get("weight", 100))
    except: weight = 100
    if not code or not assess or not (0 <= mark <= 100):
        return jsonify({"ok": False, "error": "module_code, assessment, and mark (0–100) are required"}), 400
    # Auto-fill module name from DB if not provided
    if not name:
        mod = get_module_by_code(code)
        if mod: name = mod["name"]
    add_grade(user["id"], code, name, assess, mark, weight)
    return jsonify({"ok": True, "summary": get_grade_summary(user["id"])})

@app.route("/api/grades/<int:grade_id>", methods=["DELETE"])
def api_delete_grade(grade_id):
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    delete_grade(user["id"], grade_id)
    return jsonify({"ok": True, "summary": get_grade_summary(user["id"])})

# ────────────────────────────────────────────
#  MODULES LIST (for type-ahead)
# ────────────────────────────────────────────
@app.route("/api/modules")
def list_modules():
    with get_conn() as c:
        rows = c.execute("SELECT code, name, level, credits FROM modules ORDER BY code").fetchall()
    return jsonify({"modules": [dict(r) for r in rows]})

# ────────────────────────────────────────────
#  CHAT HISTORY (login only)
# ────────────────────────────────────────────
@app.route("/api/history", methods=["GET"])
def get_history():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    session_id = request.args.get("session_id")
    limit = int(request.args.get("limit", 100))
    msgs = get_chat_history(user["id"], limit=limit, session_id=session_id)
    return jsonify({"ok": True, "messages": msgs})

@app.route("/api/history/sessions", methods=["GET"])
def history_sessions():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    sessions = get_chat_sessions(user["id"])
    return jsonify({"ok": True, "sessions": [dict(s) for s in sessions]})

@app.route("/api/history/message/<int:msg_id>", methods=["DELETE"])
def delete_message(msg_id):
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    delete_chat_message(user["id"], msg_id)
    return jsonify({"ok": True})

@app.route("/api/history/clear", methods=["DELETE"])
def clear_history():
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    session_id = request.args.get("session_id")
    clear_chat_history(user["id"], session_id)
    return jsonify({"ok": True})

# ────────────────────────────────────────────
#  VOICE OUTPUT — ElevenLabs TTS
# ────────────────────────────────────────────
@app.route("/api/speak", methods=["POST"])
def speak():
    """
    Accepts JSON: { "text": "...", "voice_id": "..." (optional) }
    Calls ElevenLabs TTS API and streams back MP3 audio.
    Falls back to JSON error if key not configured.
    """
    from config import get_elevenlabs_key, get_elevenlabs_voice_id, get_mood_voice_id
    api_key = get_elevenlabs_key()
    if not api_key:
        return jsonify({"ok": False, "error": "ElevenLabs API key not configured."}), 400

    data = request.get_json()
    if not data:
        return jsonify({"ok": False, "error": "No JSON body"}), 400

    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"ok": False, "error": "No text provided"}), 400

    # Strip markdown formatting before sending to TTS
    import re as _re
    text = _re.sub(r'\*+([^*]+)\*+', r'\1', text)   # bold/italic
    text = _re.sub(r'`([^`]+)`', r'\1', text)         # code
    text = _re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)  # links
    text = _re.sub(r'[#>─━]+', '', text)               # headers/dividers
    text = text[:1000]  # cap at 1000 chars (~60 seconds of audio)

    # Priority: explicit voice_id from request (mood voice sent by JS) → mood voices only
    # No default voice fallback — all voices are mood-linked
    mood_in_req = (data.get("mood") or "").strip().lower()
    mood_voice  = get_mood_voice_id(mood_in_req) if mood_in_req else ""
    voice_id    = (data.get("voice_id") or "").strip() or mood_voice
    if not voice_id:
        # Nothing explicitly set — use first configured mood voice as fallback
        from config import get_mood_voice_ids
        voices = get_mood_voice_ids()
        voice_id = next((v for v in voices.values() if v and v.strip()), "")
    if not voice_id:
        return jsonify({"ok": False, "error": "No voice ID configured. Set mood voices in the Voice Settings panel."}), 400

    try:
        import urllib.request, urllib.error
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        payload = json.dumps({
            "text": text,
            "model_id": "eleven_turbo_v2",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": api_key,
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            audio_data = resp.read()

        return Response(
            audio_data,
            mimetype="audio/mpeg",
            headers={"Content-Disposition": "inline", "Cache-Control": "no-cache"}
        )

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:200]
        return jsonify({"ok": False, "error": f"ElevenLabs error {e.code}: {body}"}), 502
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/speak/status", methods=["GET"])
def speak_status():
    """Let the frontend know if ElevenLabs is configured."""
    from config import has_elevenlabs_key, get_mood_voice_ids
    voices = get_mood_voice_ids()
    # Return first configured mood voice (or empty) — no global default voice
    first_voice = next((v for v in voices.values() if v and v.strip()), "")
    return jsonify({
        "enabled": has_elevenlabs_key(),
        "voice_id": first_voice,
        "mood_voices": voices,
    })

@app.route("/api/speak/key", methods=["POST"])
def save_speak_key():
    """Save ElevenLabs API key (and optional voice_id) via the UI settings panel."""
    d = request.get_json()
    key = (d.get("key") or "").strip()
    if not key:
        return jsonify({"ok": False, "error": "No key provided"}), 400
    from config import save_elevenlabs_key, CONFIG_FILE
    save_elevenlabs_key(key)
    # Optionally save voice_id
    voice_id = (d.get("voice_id") or "").strip()
    if voice_id:
        cfg = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE) as f:
                    cfg = json.load(f)
            except Exception:
                pass
        cfg["elevenlabs_voice_id"] = voice_id
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f, indent=2)
    return jsonify({"ok": True})

@app.route("/api/speak/mood-voices", methods=["GET"])
def get_mood_voices():
    """Return the saved per-mood voice IDs."""
    from config import get_mood_voice_ids
    return jsonify({"ok": True, "voices": get_mood_voice_ids()})

@app.route("/api/speak/mood-voices", methods=["POST"])
def save_mood_voices():
    """Save per-mood voice IDs. Body: { stressed, happy, sad, confused }"""
    from config import save_mood_voice_ids
    d = request.get_json(silent=True) or {}
    save_mood_voice_ids(d)
    return jsonify({"ok": True})

# ────────────────────────────────────────────
#  ONBOARDING
# ────────────────────────────────────────────
@app.route("/api/onboarding/status", methods=["GET"])
def onboarding_status():
    user = current_user()
    if not user:
        return jsonify({"needed": False, "semester": "", "has_timetable": False, "has_docs": False})
    return jsonify(needs_onboarding(user["id"]))

@app.route("/api/onboarding/complete", methods=["POST"])
def onboarding_complete():
    """Mark the current semester's onboarding as done (called after upload or explicit skip)."""
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    label = get_semester_label()
    if label:
        mark_onboarding_done(user["id"], label)
    return jsonify({"ok": True, "semester": label})

# ────────────────────────────────────────────
#  GAMIFICATION
# ────────────────────────────────────────────
@app.route("/api/stats")
def get_stats():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "guest": True})
    stats = get_user_stats(user["id"])
    streak = update_streak(user["id"])
    stats["streak"] = streak["streak"]
    stats["longest_streak"] = streak["longest"]
    stats["daily_card_needed"] = daily_card_needed(user["id"])
    stats["memory_notes"] = get_memory_notes(user["id"])
    # Build morning briefing data
    from datetime import datetime as dt
    today_name = dt.now().strftime("%A, %d %B")
    dl = []
    try:
        import datetime as _dt2
        _today2 = _dt2.date.today().isoformat()
        _cut2 = (_dt2.date.today() + _dt2.timedelta(days=14)).isoformat()
        from database import get_user_extracted_deadlines as _gued
        dl = [x for x in _gued(user["id"])
              if x.get("title") and x.get("due_date")
              and x["due_date"] >= _today2 and x["due_date"] <= _cut2][:3]
    except Exception:
        pass
    tt = []
    try:
        today_day = dt.now().strftime("%A")
        from database import get_user_timetable
        tt = [dict(t) for t in (get_user_timetable(user["id"], today_day) or [])]
    except Exception:
        pass
    stats["briefing"] = {"date": today_name, "deadlines": dl, "timetable": tt}
    return jsonify({"ok": True, "stats": stats})

@app.route("/api/stats/xp", methods=["POST"])
def record_xp():
    user = current_user()
    if not user:
        return jsonify({"ok": False})
    event = request.get_json(silent=True) or {}
    result = award_xp(user["id"], event.get("event", ""))
    return jsonify({"ok": True, **result})

@app.route("/api/daily-card/seen", methods=["POST"])
def daily_card_seen():
    user = current_user()
    if not user:
        return jsonify({"ok": False})
    mark_daily_card_seen(user["id"])
    return jsonify({"ok": True})

# ────────────────────────────────────────────
#  MODULES
# ────────────────────────────────────────────
@app.route("/api/my-modules", methods=["GET"])
def my_modules():
    """Return the student's personal module list (curated by them)."""
    user = current_user()
    if not user:
        return jsonify({"ok": False, "modules": [], "guest": True})
    mods = get_personal_modules(user["id"])
    year = int(user.get("year_of_study") or user.get("year") or 1)
    return jsonify({"ok": True, "modules": mods, "current_year": year})

@app.route("/api/my-modules", methods=["POST"])
def add_my_module():
    """Add a module to the student's personal list. Body: {module_code: 'CSY2088'}"""
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    d = request.get_json(silent=True) or {}
    code = (d.get("module_code") or "").strip().upper()
    if not code:
        return jsonify({"ok": False, "error": "module_code required"}), 400
    ok, msg, mod = add_user_module(user["id"], code)
    if not ok:
        return jsonify({"ok": False, "error": msg}), 400
    return jsonify({"ok": True, "message": msg, "module": mod})

@app.route("/api/my-modules/<code>", methods=["DELETE"])
def remove_my_module(code):
    """Remove a module from the student's personal list."""
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    removed = remove_user_module(user["id"], code.upper())
    return jsonify({"ok": removed, "message": f"Module {code.upper()} removed." if removed else "Module not found."})

# ────────────────────────────────────────────
#  STATUS
# ────────────────────────────────────────────
@app.route("/api/status")
def status():
    user = current_user()
    return jsonify({
        "mode": session.get("mode","guest"),
        "logged_in": user is not None,
        "name": user["name"] if user else None,
        "has_timetable": has_timetable(user["id"]) if user else False,
    })

# ──────────────────────────────────────────────────────────
#  ADMIN DASHBOARD
# ──────────────────────────────────────────────────────────
def _admin_auth():
    """Return True if an individual admin account is logged in."""
    return bool(session.get("admin_username"))

def _admin_user():
    """Return current admin username or 'unknown'."""
    return session.get("admin_username", "unknown")

@app.route("/admin")
def admin_dashboard():
    if not _admin_auth():
        return redirect("/admin/login")
    try:
        stats = get_admin_stats()
    except Exception as e:
        stats = {"error": str(e)}
    try:
        users = get_all_users()
    except Exception:
        users = []
    from mailer import get_config_summary
    email_cfg = {}
    try:
        email_cfg = get_config_summary()
    except Exception:
        email_cfg = {"configured": False, "mail_user": "", "mail_host": "smtp.gmail.com", "mail_port": 587}
    announcement = ""
    try:
        announcement = get_active_announcement() or ""
    except Exception:
        pass
    audit_log = []
    try:
        audit_log = get_admin_audit_log(50)
    except Exception:
        pass
    admin_accounts = []
    try:
        admin_accounts = get_all_admin_accounts()
    except Exception:
        pass
    return render_template(
        "admin.html",
        stats=stats,
        users=users,
        announcement=announcement,
        email_cfg=email_cfg,
        email_configured=email_cfg.get("configured", False),
        mail_user=email_cfg.get("mail_user", ""),
        mail_host=email_cfg.get("mail_host", "smtp.gmail.com"),
        admin_email=email_cfg.get("mail_user", ""),
        csrf_token=session.get("csrf_token", ""),
        admin_username=_admin_user(),
        audit_log=audit_log,
        admin_accounts=admin_accounts,
    )

@app.route("/api/admin/delete-user/<int:user_id>", methods=["DELETE"])
def api_admin_delete_user(user_id):
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    # Prevent self-delete accidents — block if user_id is current session user
    current = current_user()
    if current and current["id"] == user_id:
        return jsonify({"ok": False, "error": "Cannot delete the currently logged-in user."}), 400
    deleted = delete_user(user_id)
    if deleted:
        log_admin_action(_admin_user(), "delete_user", str(user_id), f"User {user_id} permanently deleted")
        return jsonify({"ok": True, "message": f"User {user_id} deleted."})
    return jsonify({"ok": False, "error": "User not found."}), 404

@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        uname = (request.form.get("username") or
                 (request.get_json(silent=True) or {}).get("username","")).strip()
        pw    = (request.form.get("password") or
                 (request.get_json(silent=True) or {}).get("password",""))
        if uname and verify_admin(uname, pw):
            session["admin_username"] = uname
            admin_login_success(uname)
            log_admin_action(uname, "login", "", "Admin logged in")
            return redirect("/admin")
        return render_template("admin_login.html", error="Wrong username or password.")
    return render_template("admin_login.html", error=None)

@app.route("/admin/logout")
def admin_logout():
    if _admin_auth():
        log_admin_action(_admin_user(), "logout", "", "Admin logged out")
    session.pop("admin_username", None)
    return redirect("/admin/login")

@app.route("/api/admin/stats")
def api_admin_stats():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    try:
        return jsonify({"ok": True, "stats": get_admin_stats()})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/quiz/history-by-module")
def api_quiz_history_by_module():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    return jsonify({"ok": True, "history": get_quiz_history_by_module(user["id"])})

# ──────────────────────────────────────────────────────────
#  ANNOUNCEMENT
# ──────────────────────────────────────────────────────────
@app.route("/api/announcement", methods=["GET"])
def api_get_announcement():
    ann = get_active_announcement()
    return jsonify({"ok": True, "announcement": ann})

@app.route("/api/admin/announcement", methods=["POST"])
def api_set_announcement():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    msg = (request.get_json(silent=True) or {}).get("message","").strip()
    if not msg:
        return jsonify({"ok": False, "error": "Message required"}), 400
    set_announcement(msg)
    log_admin_action(_admin_user(), "set_announcement", "", msg[:100])
    return jsonify({"ok": True})

@app.route("/api/admin/announcement", methods=["DELETE"])
def api_clear_announcement():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    clear_announcement()
    log_admin_action(_admin_user(), "clear_announcement", "", "Banner dismissed")
    return jsonify({"ok": True})

# ──────────────────────────────────────────────────────────
#  DAILY CHALLENGE
# ──────────────────────────────────────────────────────────
@app.route("/api/daily-challenge", methods=["GET", "POST"])
def api_daily_challenge():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401

    if request.method == "GET":
        data = get_todays_challenge(user["id"])
        if not data:
            return jsonify({"ok": False, "error": "No questions available"})
        streak = get_challenge_streak(user["id"])
        # Flatten: expose question fields and already_done at top level
        q = data.get("question") or {}
        # Parse options into a list for easy rendering
        opts = []
        for key in ("option_a", "option_b", "option_c", "option_d"):
            if q.get(key):
                opts.append(q[key])
        q["options"] = json.dumps(opts)
        return jsonify({
            "ok":          True,
            "challenge":   q,
            "already_done": data.get("already_done", False),
            "was_correct":  bool(data.get("correct")) if data.get("already_done") else None,
            "streak":      streak,
        })

    # POST — submit answer (server-side validation)
    try:
        _verify_csrf()
    except Exception:
        return jsonify({"ok": False, "error": "CSRF"}), 403
    body    = request.get_json(silent=True) or {}
    qid     = body.get("question_id")
    answer  = (body.get("answer") or "").strip()
    if not qid or not answer:
        return jsonify({"ok": False, "error": "question_id and answer required"}), 400
    # Look up correct answer from DB
    correct_answer = None
    explanation    = ""
    try:
        from database import get_conn as _gc
        with _gc() as _c:
            row = _c.execute(
                "SELECT correct_answer, explanation, option_a, option_b, option_c, option_d FROM quiz_questions WHERE id=?",
                (qid,)
            ).fetchone()
            if row:
                correct_answer = row["correct_answer"]
                explanation    = row["explanation"] or ""
    except Exception:
        pass
    if correct_answer is None:
        return jsonify({"ok": False, "error": "Question not found"}), 404
    # For MCQ: answer is one of the option texts; correct_answer is A/B/C/D letter
    # Try matching by letter first, then by text content
    opts_map = {}
    if row:
        for letter, key in [("A","option_a"),("B","option_b"),("C","option_c"),("D","option_d")]:
            if row[key]:
                opts_map[letter] = row[key]
    # Determine submitted letter
    submitted_letter = answer.upper()
    if submitted_letter not in opts_map:
        # User submitted full text — find which letter it matches
        for letter, text in opts_map.items():
            if text.strip().lower() == answer.strip().lower():
                submitted_letter = letter
                break
    is_correct = (submitted_letter == correct_answer.upper())
    xp_gain = 30 if is_correct else 0
    mark_challenge_done(user["id"], qid, is_correct, xp_gain)
    if is_correct:
        award_xp(user["id"], "daily_challenge")
    streak = get_challenge_streak(user["id"])
    return jsonify({
        "ok":             True,
        "correct":        is_correct,
        "correct_answer": opts_map.get(correct_answer.upper(), correct_answer),
        "explanation":    explanation,
        "xp_earned":      xp_gain,
        "streak":         streak,
    })

# ──────────────────────────────────────────────────────────
#  LEADERBOARD
# ──────────────────────────────────────────────────────────
@app.route("/api/leaderboard")
def api_leaderboard():
    board = get_leaderboard(10)
    user  = current_user()
    my_rank = my_xp = my_level = None
    if user:
        rank_data = get_user_rank(user["id"])
        my_rank   = rank_data.get("rank")
        my_xp     = rank_data.get("xp", 0)
        my_level  = rank_data.get("level", "🐣 Newbie")
        # Anonymise: only show current user's own name, mask others
        for entry in board:
            if entry["user_id"] != user["id"]:
                entry["name"] = f"Student {entry['rank']}"
    # Strip internal user_id from output
    for entry in board:
        entry.pop("user_id", None)
    return jsonify({
        "ok":         True,
        "leaderboard": board,
        "your_rank":  my_rank,
        "your_xp":    my_xp,
        "your_level": my_level,
    })

# ──────────────────────────────────────────────────────────
#  PAST PAPERS
# ──────────────────────────────────────────────────────────
@app.route("/api/past-papers")
def api_past_papers():
    code = request.args.get("module","").strip().upper()
    if not code:
        return jsonify({"ok": False, "error": "module param required"}), 400
    return jsonify({"ok": True, "papers": get_past_papers(code)})

@app.route("/api/admin/past-papers", methods=["POST"])
def api_add_past_paper():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    d = request.get_json(silent=True) or {}
    code  = d.get("module_code","").strip().upper()
    title = d.get("title","").strip()
    url   = d.get("url","").strip()
    year  = d.get("year")
    if not code or not title or not url:
        return jsonify({"ok": False, "error": "module_code, title and url required"}), 400
    mod = get_module_by_code(code)
    if not mod:
        return jsonify({"ok": False, "error": f"Module {code} not found"}), 404
    add_past_paper(mod["id"], title, url, year)
    return jsonify({"ok": True})

@app.route("/api/admin/past-papers/<int:paper_id>", methods=["DELETE"])
def api_delete_past_paper(paper_id):
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    delete_past_paper(paper_id)
    return jsonify({"ok": True})

@app.route("/api/admin/past-papers/all")
def api_all_past_papers():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    return jsonify({"ok": True, "papers": get_all_past_papers()})

# ──────────────────────────────────────────────────────────
#  ADMIN — DAILY CHALLENGE QUESTIONS
# ──────────────────────────────────────────────────────────
@app.route("/api/admin/challenge-questions", methods=["GET"])
def api_admin_get_challenges():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    with get_conn() as c:
        rows = c.execute(
            "SELECT id, module_id, question_text, option_a, option_b, option_c, option_d, "
            "correct_answer, difficulty, explanation, "
            "(SELECT code FROM modules WHERE id=qq.module_id) AS module_code "
            "FROM quiz_questions qq WHERE is_daily_challenge=1 ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return jsonify({"ok": True, "questions": [dict(r) for r in rows]})

@app.route("/api/admin/challenge-questions", methods=["POST"])
def api_admin_add_challenge():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    d = request.get_json(silent=True) or {}
    code       = (d.get("module_code") or "").strip().upper()
    question   = (d.get("question_text") or "").strip()
    opt_a      = (d.get("option_a") or "").strip()
    opt_b      = (d.get("option_b") or "").strip()
    opt_c      = (d.get("option_c") or "").strip()
    opt_d      = (d.get("option_d") or "").strip()
    correct    = (d.get("correct_answer") or "A").strip().upper()
    difficulty = (d.get("difficulty") or "Medium").strip()
    explanation= (d.get("explanation") or "").strip()
    if not question or not opt_a or not opt_b:
        return jsonify({"ok": False, "error": "Question and at least options A & B are required"}), 400
    with get_conn() as c:
        mod = c.execute("SELECT id FROM modules WHERE UPPER(code)=?", (code,)).fetchone() if code else None
        mod_id = mod["id"] if mod else None
        c.execute(
            "INSERT INTO quiz_questions (module_id, question_text, option_a, option_b, option_c, option_d, "
            "correct_answer, difficulty, explanation, is_daily_challenge) VALUES (?,?,?,?,?,?,?,?,?,1)",
            (mod_id, question, opt_a, opt_b, opt_c or None, opt_d or None, correct, difficulty, explanation)
        )
    log_admin_action(_admin_user(), "add_challenge_question", code, f"Q: {question[:60]}")
    return jsonify({"ok": True, "message": "Question added to the daily challenge pool ✅"})

@app.route("/api/admin/challenge-questions/<int:qid>", methods=["DELETE"])
def api_admin_delete_challenge(qid):
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    with get_conn() as c:
        c.execute("DELETE FROM quiz_questions WHERE id=?", (qid,))
    return jsonify({"ok": True})

# ──────────────────────────────────────────────────────────
#  TIMETABLE CLASHES
# ──────────────────────────────────────────────────────────
@app.route("/api/timetable/clashes")
def api_timetable_clashes():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    clashes = get_timetable_clashes(user["id"])
    return jsonify({"ok": True, "clashes": clashes})

# ──────────────────────────────────────────────────────────
#  DEADLINES (for countdown chip + frontend use)
# ──────────────────────────────────────────────────────────
@app.route("/api/deadlines")
def api_get_deadlines():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "deadlines": []})
    try:
        from database import get_user_extracted_deadlines
        import datetime as _dt
        today = _dt.date.today().isoformat()
        # Only show deadlines extracted from the student's own uploaded assessment briefs
        ext = get_user_extracted_deadlines(user["id"])
        dl = []
        for x in ext:
            if x.get("title") and x.get("due_date") and x["due_date"] >= today:
                dl.append({
                    "code":       x.get("module_code") or "—",
                    "name":       x.get("module_code") or "Uploaded doc",
                    "title":      x["title"],
                    "due_date":   x["due_date"],
                    "weight_pct": 0,
                    "type":       "CW",
                    "from_doc":   True,
                    "filename":   x.get("filename") or "",
                })
        dl.sort(key=lambda d: d.get("due_date", ""))
    except Exception:
        dl = []
    return jsonify({"ok": True, "deadlines": dl})

# ──────────────────────────────────────────────────────────
#  MEMORY NOTES
# ──────────────────────────────────────────────────────────
@app.route("/api/memory", methods=["GET"])
def api_get_memory():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "notes": []})
    notes_raw = get_memory_notes(user["id"]) or ""
    notes = [n.strip() for n in notes_raw.split("\n") if n.strip()] if notes_raw else []
    return jsonify({"ok": True, "notes": notes})

@app.route("/api/memory", methods=["POST"])
def api_save_memory():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    note = (request.get_json(silent=True) or {}).get("note","").strip()
    if not note:
        return jsonify({"ok": False, "error": "Note required"}), 400
    save_memory_note(user["id"], note)
    return jsonify({"ok": True})

@app.route("/api/memory", methods=["DELETE"])
def api_clear_memory():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    clear_memory_notes(user["id"])
    return jsonify({"ok": True})

# ──────────────────────────────────────────────────────────
#  EXPORT DEADLINES AS .ICS
# ──────────────────────────────────────────────────────────
@app.route("/api/export-ics")
def api_export_ics():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    from database import get_user_extracted_deadlines
    deadlines = get_user_extracted_deadlines(user["id"])
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Akosotto//UON Study Buddy//EN",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Akosotto Deadlines",
        "X-WR-TIMEZONE:Europe/London",
    ]
    for d in deadlines:
        try:
            if not d.get("due_date"):
                continue
            due = d["due_date"].replace("-", "")  # YYYYMMDD
            uid_str = f"akosotto-ext-{d['id']}@uon"
            _mod = d.get("module_code") or "UON"
            _title = d.get("title") or "Deadline"
            _fname = f" (from {d['filename']})" if d.get("filename") else ""
            lines += [
                "BEGIN:VEVENT",
                f"UID:{uid_str}",
                f"DTSTART;VALUE=DATE:{due}",
                f"DTEND;VALUE=DATE:{due}",
                f"SUMMARY:{_mod} — {_title}",
                f"DESCRIPTION:From uploaded assessment brief{_fname}.",
                f"CATEGORIES:DEADLINE",
                "END:VEVENT",
            ]
        except Exception:
            continue
    lines.append("END:VCALENDAR")
    ics = "\r\n".join(lines)
    return Response(ics, mimetype="text/calendar",
                    headers={"Content-Disposition": "attachment; filename=akosotto_deadlines.ics"})

# ──────────────────────────────────────────────────────────
#  ADMIN: EMAIL TEST + EXPORT/IMPORT CSV
# ──────────────────────────────────────────────────────────
@app.route("/api/admin/test-email", methods=["POST"])
def api_admin_test_email():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    from mailer import is_configured, send_email, _get_smtp_config
    if not is_configured():
        return jsonify({"ok": False, "error": "Email not configured — set MAIL_USER and App Password in Email Config above."})
    body = request.get_json(silent=True) or {}
    # Resolve 'to': from request body → DB configured address → blank (will fail with clear error)
    to = body.get("to","").strip() or _get_smtp_config().get("user","")
    try:
        send_email(to, "✅ Akosotto — Email Test",
                   "<h2 style='font-family:sans-serif'>✅ Email is working!</h2><p>Your Akosotto email reminders are configured correctly.</p>")
        return jsonify({"ok": True, "message": f"Test email sent to {to}"})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})

@app.route("/api/admin/export-users")
def api_admin_export_users():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    rows = get_users_csv_rows()
    log_admin_action(_admin_user(), "export_users_csv", "", f"Exported {len(rows)} user records")
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        "id","name","student_id","email","year_of_study","course","course_code",
        "joined","xp","streak","messages","last_active"
    ])
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=akosotto_users.csv"}
    )

@app.route("/api/admin/import-csv", methods=["POST"])
def api_admin_import_csv():
    """Bulk import modules or deadlines from CSV. Expects 'type' field + CSV file."""
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    import_type = request.form.get("type","").lower()
    f = request.files.get("file")
    if not f:
        return jsonify({"ok": False, "error": "No file uploaded"}), 400
    content = f.read().decode("utf-8-sig", errors="replace")
    reader  = csv.DictReader(io.StringIO(content))
    rows    = list(reader)
    if not rows:
        return jsonify({"ok": False, "error": "CSV is empty"}), 400

    from database import get_conn as _gc
    inserted = 0
    errors   = []

    if import_type == "deadlines":
        # Expected columns: module_code, title, type, due_date, weight_pct
        with _gc() as c:
            for i, row in enumerate(rows, 1):
                try:
                    mod = c.execute("SELECT id FROM modules WHERE UPPER(code)=UPPER(?)",
                                    (row.get("module_code","").strip(),)).fetchone()
                    if not mod:
                        errors.append(f"Row {i}: Module '{row.get('module_code')}' not found")
                        continue
                    c.execute(
                        "INSERT INTO deadlines (module_id,title,type,due_date,weight_pct) VALUES (?,?,?,?,?)",
                        (mod["id"], row.get("title","Untitled").strip(),
                         row.get("type","CW").strip(),
                         row.get("due_date","").strip(),
                         int(row.get("weight_pct",0) or 0))
                    )
                    inserted += 1
                except Exception as e:
                    errors.append(f"Row {i}: {e}")

    elif import_type == "past_papers":
        # Expected columns: module_code, title, url, year
        with _gc() as c:
            for i, row in enumerate(rows, 1):
                try:
                    mod = c.execute("SELECT id FROM modules WHERE UPPER(code)=UPPER(?)",
                                    (row.get("module_code","").strip(),)).fetchone()
                    if not mod:
                        errors.append(f"Row {i}: Module '{row.get('module_code')}' not found")
                        continue
                    c.execute(
                        "INSERT INTO past_papers (module_id, title, url, year) VALUES (?,?,?,?)",
                        (mod["id"], row.get("title","").strip(),
                         row.get("url","").strip(),
                         int(row.get("year",0) or 0) or None)
                    )
                    inserted += 1
                except Exception as e:
                    errors.append(f"Row {i}: {e}")
    elif import_type == "modules":
        # Expected columns: course_code, module_code, module_name, year, semester, credits, compulsory
        # Upserts into modules table then course_modules table.
        with _gc() as c:
            for i, row in enumerate(rows, 1):
                try:
                    course_code = row.get("course_code","").strip().upper()
                    module_code = row.get("module_code","").strip().upper()
                    module_name = row.get("module_name","").strip()
                    year        = int(row.get("year",2) or 2)
                    semester    = row.get("semester","Autumn").strip() or "Autumn"
                    credits     = int(row.get("credits",20) or 20)
                    compulsory  = int(row.get("compulsory",1) or 1)
                    if not module_code or not module_name:
                        errors.append(f"Row {i}: module_code and module_name are required")
                        continue
                    # Upsert module
                    c.execute("""
                        INSERT INTO modules (code, name, level, credits, semester)
                        VALUES (?,?,?,?,?)
                        ON CONFLICT(code) DO UPDATE SET
                            name=excluded.name,
                            level=excluded.level,
                            credits=excluded.credits,
                            semester=excluded.semester
                    """, (module_code, module_name, year, credits, semester))
                    mod_id = c.execute("SELECT id FROM modules WHERE code=?", (module_code,)).fetchone()["id"]
                    # Link to course if course_code provided
                    if course_code:
                        course = c.execute("SELECT id FROM courses WHERE UPPER(code)=?", (course_code,)).fetchone()
                        if not course:
                            errors.append(f"Row {i}: Course '{course_code}' not found — module added but not linked")
                        else:
                            c.execute("""
                                INSERT INTO course_modules (course_id, module_id, year, compulsory)
                                VALUES (?,?,?,?)
                                ON CONFLICT(course_id, module_id) DO UPDATE SET
                                    year=excluded.year,
                                    compulsory=excluded.compulsory
                            """, (course["id"], mod_id, year, compulsory))
                    inserted += 1
                except Exception as e:
                    errors.append(f"Row {i}: {e}")
        log_admin_action(_admin_user(), "import_modules", "", f"{inserted} modules imported via CSV")

    else:
        return jsonify({"ok": False, "error": f"Unknown import type '{import_type}'. Use 'deadlines', 'past_papers', or 'modules'"}), 400

    return jsonify({"ok": True, "inserted": inserted, "errors": errors})


@app.route("/api/admin/module-import-template")
def api_module_import_template():
    """Download a CSV template for bulk module import."""
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    csv_content = (
        "course_code,module_code,module_name,year,semester,credits,compulsory\n"
        "BSC-AIDS,CSY2082,Introduction to Artificial Intelligence,2,Autumn,20,1\n"
        "BSC-AIDS,CSY2087,Data Structures and Algorithms,2,Autumn,20,1\n"
        "BSC-CS,CSY2020,Object Oriented Programming,2,Autumn,20,1\n"
    )
    from flask import Response
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=module_import_template.csv"}
    )

# ──────────────────────────────────────────────────────────
#  ADMIN: SEND MANUAL DEADLINE REMINDERS
# ──────────────────────────────────────────────────────────
@app.route("/api/admin/send-reminder", methods=["POST"])
def api_admin_send_reminder():
    """
    Send a manual deadline reminder to a specific student (by email)
    or to ALL students who have upcoming deadlines in the next 14 days.
    Body: { "to": "student@email.com" }  OR  { "to": "all" }
    """
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    from mailer import is_configured, send_email
    if not is_configured():
        return jsonify({"ok": False, "error": "Email not configured — set MAIL_USER and App Password in Email Config below."}), 400

    body = request.get_json(silent=True) or {}
    target = (body.get("to") or "").strip().lower()
    if not target:
        return jsonify({"ok": False, "error": "Provide a student email address or 'all'"}), 400

    import datetime as _dtr
    from database import get_user_extracted_deadlines as _gued

    _today = _dtr.date.today().isoformat()
    _cutoff = (_dtr.date.today() + _dtr.timedelta(days=14)).isoformat()

    def _build_reminder_html(user_name, deadlines):
        rows = ""
        for d in deadlines[:10]:
            code  = d.get("module_code") or "—"
            title = d.get("title") or "Deadline"
            due   = d.get("due_date") or "—"
            rows += f"<tr><td style='padding:8px 12px;border-bottom:1px solid #e2e8f0'>{code}</td><td style='padding:8px 12px;border-bottom:1px solid #e2e8f0'>{title}</td><td style='padding:8px 12px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#e53e3e'>{due}</td></tr>"
        return f"""<!DOCTYPE html>
<html><head><meta charset='UTF-8'/></head>
<body style='font-family:\"Segoe UI\",sans-serif;background:#f8fafc;padding:32px'>
<div style='max-width:600px;margin:0 auto;background:#fff;border-radius:12px;padding:32px;box-shadow:0 2px 8px rgba(0,0,0,.08)'>
<h2 style='color:#1e293b;margin-top:0'>📅 Deadline Reminder — Akosotto</h2>
<p style='color:#475569'>Hi <strong>{user_name}</strong>,</p>
<p style='color:#475569'>Your module administrator has sent you a reminder about upcoming deadlines:</p>
<table style='width:100%;border-collapse:collapse;margin:20px 0'>
<thead><tr style='background:#f1f5f9'>
<th style='padding:10px 12px;text-align:left;color:#64748b;font-size:13px'>Module</th>
<th style='padding:10px 12px;text-align:left;color:#64748b;font-size:13px'>Assignment</th>
<th style='padding:10px 12px;text-align:left;color:#64748b;font-size:13px'>Due Date</th>
</tr></thead><tbody>{rows}</tbody></table>
<p style='color:#64748b;font-size:13px;margin-top:24px'>Log in to <a href='#' style='color:#f18f01'>Akosotto</a> to see all your deadlines and study suggestions.</p>
</div></body></html>"""

    sent_count = 0
    errors = []

    with get_conn() as c:
        if target == "all":
            # Find all users with email consent and upcoming extracted deadlines
            users_q = c.execute(
                "SELECT id, name, email FROM users WHERE email IS NOT NULL AND email != '' AND email_consent=1"
            ).fetchall()
            eligible = [dict(u) for u in users_q]
        else:
            u = c.execute(
                "SELECT id, name, email FROM users WHERE LOWER(email)=? AND email_consent=1",
                (target,)
            ).fetchone()
            eligible = [dict(u)] if u else []

    if not eligible:
        msg = "No eligible students found (check email address or consent settings)."
        return jsonify({"ok": False, "error": msg}), 404

    for u in eligible:
        try:
            deadlines = [
                x for x in _gued(u["id"])
                if x.get("title") and x.get("due_date")
                and x["due_date"] >= _today and x["due_date"] <= _cutoff
            ]
            if not deadlines:
                continue  # Skip users with no upcoming deadlines
            html = _build_reminder_html(u["name"] or "Student", deadlines)
            send_email(u["email"], "📅 Upcoming Deadlines — Akosotto Reminder", html)
            sent_count += 1
        except Exception as e:
            errors.append(f"{u.get('email','?')}: {str(e)}")

    log_admin_action(_admin_user(), "send_manual_reminder", target,
                     f"Sent to {sent_count} student(s). Errors: {len(errors)}")

    if errors:
        return jsonify({"ok": True, "message": f"Sent to {sent_count} student(s). {len(errors)} error(s).", "errors": errors})
    if sent_count == 0:
        return jsonify({"ok": True, "message": "No students had upcoming deadlines in the next 14 days — nothing sent."})
    return jsonify({"ok": True, "message": f"✅ Reminder sent to {sent_count} student(s) successfully!"})

# ──────────────────────────────────────────────────────────
#  ADMIN: EMAIL CONFIG (save SMTP creds to DB)
# ──────────────────────────────────────────────────────────
@app.route("/api/admin/email-config", methods=["GET","POST"])
def api_admin_email_config():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    from mailer import get_config_summary
    if request.method == "GET":
        return jsonify({"ok": True, "config": get_config_summary()})
    body = request.get_json(silent=True) or {}
    fields = ["MAIL_USER","MAIL_PASSWORD","MAIL_HOST","MAIL_PORT","MAIL_TLS","MAIL_FROM_NAME","APP_URL"]
    for f in fields:
        v = body.get(f, "").strip()
        if v:
            set_app_setting(f, v)
    log_admin_action(_admin_user(), "update_email_config", "", "SMTP settings updated via admin panel")
    return jsonify({"ok": True, "message": "Email config saved. Test it below."})

# ──────────────────────────────────────────────────────────
#  ADMIN: ADMIN ACCOUNT MANAGEMENT
# ──────────────────────────────────────────────────────────
@app.route("/api/admin/accounts", methods=["GET"])
def api_list_admin_accounts():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    return jsonify({"ok": True, "accounts": get_all_admin_accounts()})

@app.route("/api/admin/accounts", methods=["POST"])
def api_create_admin_account():
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    body = request.get_json(silent=True) or {}
    ok, msg = create_admin_account(
        body.get("username",""), body.get("password",""), body.get("role","admin")
    )
    if ok:
        log_admin_action(_admin_user(), "create_admin", body.get("username",""), msg)
    return jsonify({"ok": ok, "message": msg})

@app.route("/api/admin/accounts/<int:account_id>", methods=["DELETE"])
def api_delete_admin_account(account_id):
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    ok, msg = delete_admin_account(account_id, _admin_user())
    if ok:
        log_admin_action(_admin_user(), "delete_admin", str(account_id), msg)
    return jsonify({"ok": ok, "message": msg})

@app.route("/api/admin/accounts/<int:account_id>/password", methods=["POST"])
def api_update_admin_password(account_id):
    if not _admin_auth():
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    body = request.get_json(silent=True) or {}
    ok, msg = update_admin_password(account_id, body.get("password",""))
    if ok:
        log_admin_action(_admin_user(), "reset_admin_password", str(account_id), "Password changed")
    return jsonify({"ok": ok, "message": msg})

# ──────────────────────────────────────────────────────────
#  REMINDER PREFERENCES
# ──────────────────────────────────────────────────────────
@app.route("/api/me/reminder-prefs", methods=["GET","POST"])
def api_reminder_prefs():
    """Get or set the student's deadline reminder preferences.
    GET  → { ok, reminder_days, email_consent }
    POST → { reminder_days: 1|3|7|14, email_consent: true|false }
    """
    user = current_user()
    if not user: return jsonify({"ok": False, "error": "Login required"}), 401
    if request.method == "POST":
        d = request.get_json(silent=True) or {}
        reminder_days = int(d.get("reminder_days", 3))
        if reminder_days not in (1, 2, 3, 5, 7, 14):
            reminder_days = 3
        email_consent = bool(d.get("email_consent", True))
        with get_conn() as c:
            c.execute("UPDATE users SET reminder_days=?, email_consent=? WHERE id=?",
                      (reminder_days, 1 if email_consent else 0, user["id"]))
        return jsonify({"ok": True, "reminder_days": reminder_days, "email_consent": email_consent})
    # GET
    with get_conn() as c:
        row = c.execute("SELECT reminder_days, email_consent FROM users WHERE id=?",
                        (user["id"],)).fetchone()
    return jsonify({
        "ok": True,
        "reminder_days": row["reminder_days"] if row and row["reminder_days"] else 3,
        "email_consent": bool(row["email_consent"]) if row else True,
    })

#  GDPR: UNSUBSCRIBE + DATA EXPORT + EMAIL CONSENT
# ──────────────────────────────────────────────────────────
@app.route("/unsubscribe/<int:user_id>/<token>")
def unsubscribe(user_id, token):
    if not _verify_unsub_token(user_id, token):
        return "<h2 style='font-family:sans-serif;padding:40px'>Invalid or expired unsubscribe link.</h2>", 400
    set_email_consent(user_id, False)
    return """<!DOCTYPE html><html><head><meta charset='UTF-8'/>
<title>Unsubscribed — Akosotto</title>
<style>body{font-family:'Segoe UI',sans-serif;background:#0e1117;color:#e2e8f0;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}
.box{background:#161b27;border-radius:16px;padding:48px 40px;text-align:center;max-width:440px;border:1px solid rgba(255,255,255,.08)}
h2{color:#86efac;margin-bottom:12px}p{color:#94a3b8;line-height:1.6}a{color:#f18f01;text-decoration:none}</style>
</head><body><div class='box'>
<h2>✅ Unsubscribed</h2>
<p>You've been removed from Akosotto deadline reminder emails.<br/>
You can re-enable reminders any time from your account settings.</p>
<p style='margin-top:20px'><a href='/chat'>← Back to Akosotto</a></p>
</div></body></html>"""

@app.route("/api/me/export")
def api_me_export():
    """GDPR Article 15/20 — right of access and data portability."""
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    data = get_user_data_export(user["id"])
    return Response(
        json.dumps(data, indent=2, default=str),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=my_akosotto_data.json"}
    )

@app.route("/api/me/email-consent", methods=["GET","POST"])
def api_me_email_consent():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        consent = bool(body.get("consent", True))
        set_email_consent(user["id"], consent)
        return jsonify({"ok": True, "email_consent": consent})
    with get_conn() as c:
        row = c.execute("SELECT email_consent FROM users WHERE id=?", (user["id"],)).fetchone()
    consent = bool(row["email_consent"]) if row else True
    return jsonify({"ok": True, "email_consent": consent})


if __name__ == "__main__":
    init_db()
    init_admin_account()           # seed default admin if none exists
    from database import get_conn
    with get_conn() as c:
        count = c.execute("SELECT COUNT(*) FROM modules").fetchone()[0]
    if count == 0:
        from seed_data import seed; seed()
    print("\n🤖 Akosotto → http://127.0.0.1:5000\n")
    app.run(debug=True, use_reloader=True, host="0.0.0.0", port=5000)
