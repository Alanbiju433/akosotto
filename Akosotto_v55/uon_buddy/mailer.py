"""
Akosotto — Email Reminder System
Sends deadline reminders at 4, 2, and 1 day(s) before due dates.
Uses Gmail SMTP (or any SMTP server) via stdlib smtplib.

Setup:
  Set environment variables before running:
    MAIL_USER      = your Gmail address (e.g. akosotto@gmail.com)
    MAIL_PASSWORD  = your Gmail App Password (not your normal password)
                     Generate at: myaccount.google.com → Security → App Passwords
    MAIL_HOST      = smtp.gmail.com  (default)
    MAIL_PORT      = 587             (default)
"""
import smtplib, os, logging, hmac, hashlib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

log = logging.getLogger("ako.mailer")

SECRET_KEY     = os.environ.get("SECRET_KEY",      "uon_buddy_csy2088_dev_2025")

def _get_smtp_config() -> dict:
    """
    Return SMTP config. Priority:
      1. Environment variables (MAIL_USER, MAIL_PASSWORD, MAIL_HOST, MAIL_PORT)
      2. DB app_settings (set from admin panel)
    """
    def _safe_port(val: str, default: int = 587) -> int:
        """Parse SMTP port safely — returns default if val is blank or non-numeric."""
        try:
            return int(str(val).strip()) if val else default
        except (ValueError, TypeError):
            return default

    def _clean_pw(pw: str) -> str:
        """Strip spaces from Google App Passwords (displayed as 'xxxx xxxx xxxx xxxx')."""
        return pw.replace(" ", "").strip() if pw else pw

    env_user = os.environ.get("MAIL_USER", "")
    env_pw   = os.environ.get("MAIL_PASSWORD", "")
    if env_user and env_pw:
        _port = _safe_port(os.environ.get("MAIL_PORT", "587"))
        _tls  = os.environ.get("MAIL_TLS", "starttls")
        if _port == 465: _tls = "ssl"
        elif _port == 587: _tls = "starttls"
        return {
            "host":      os.environ.get("MAIL_HOST",      "smtp.gmail.com"),
            "port":      _port,
            "tls":       _tls,
            "user":      env_user.strip(),
            "password":  _clean_pw(env_pw),
            "from_name": os.environ.get("MAIL_FROM_NAME", "Akosotto — UON Study Buddy"),
            "app_url":   os.environ.get("APP_URL",         "http://localhost:5000"),
        }
    # Fall back to DB settings
    try:
        from database import get_app_setting
        db_user = get_app_setting("MAIL_USER")
        db_pw   = get_app_setting("MAIL_PASSWORD")
        if db_user and db_pw:
            _port = _safe_port(get_app_setting("MAIL_PORT", "587"))
            _tls  = get_app_setting("MAIL_TLS", "starttls")  # "starttls" or "ssl"
            # Auto-detect: port 465 always means SSL, port 587 always means STARTTLS
            if _port == 465:
                _tls = "ssl"
            elif _port == 587:
                _tls = "starttls"
            return {
                "host":      get_app_setting("MAIL_HOST", "smtp.gmail.com"),
                "port":      _port,
                "tls":       _tls,
                "user":      db_user.strip(),
                "password":  _clean_pw(db_pw),
                "from_name": get_app_setting("MAIL_FROM_NAME", "Akosotto — UON Study Buddy"),
                "app_url":   get_app_setting("APP_URL", "http://localhost:5000"),
            }
    except Exception:
        pass
    return {}

# Legacy module-level names kept for backward compatibility
MAIL_HOST      = os.environ.get("MAIL_HOST",      "smtp.gmail.com")
try:
    MAIL_PORT  = int(os.environ.get("MAIL_PORT",  "587") or "587")
except (ValueError, TypeError):
    MAIL_PORT  = 587
MAIL_USER      = os.environ.get("MAIL_USER",      "")
MAIL_PASSWORD  = os.environ.get("MAIL_PASSWORD",  "")
MAIL_FROM_NAME = os.environ.get("MAIL_FROM_NAME", "Akosotto — UON Study Buddy")
APP_URL        = os.environ.get("APP_URL",         "http://localhost:5000")

def _unsub_token(user_id: int) -> str:
    key = SECRET_KEY.encode()
    msg = f"unsub:{user_id}".encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()[:32]

def _unsub_url(user_id: int) -> str:
    cfg = _get_smtp_config()
    base = cfg.get("app_url", APP_URL)
    return f"{base}/unsubscribe/{user_id}/{_unsub_token(user_id)}"

def is_configured() -> bool:
    cfg = _get_smtp_config()
    return bool(cfg.get("user") and cfg.get("password"))

def get_config_summary() -> dict:
    """Return safe (non-sensitive) config summary for admin display."""
    cfg = _get_smtp_config()
    source = "env" if (os.environ.get("MAIL_USER") and os.environ.get("MAIL_PASSWORD")) else "db"
    return {
        "configured": bool(cfg.get("user") and cfg.get("password")),
        "mail_user":  cfg.get("user", ""),
        "mail_host":  cfg.get("host", "smtp.gmail.com"),
        "mail_port":  cfg.get("port", 587),
        "source":     source,
    }

# ──────────────────────────────────────────────────────────
#  CORE SEND
# ──────────────────────────────────────────────────────────
def send_email(to_addr: str, subject: str, html_body: str, text_body: str = None):
    cfg = _get_smtp_config()
    if not cfg.get("user") or not cfg.get("password"):
        raise RuntimeError("Email not configured. Set credentials in Admin → Email Config.")
    if not to_addr or "@" not in to_addr:
        raise ValueError(f"Invalid recipient address: '{to_addr}'")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"{cfg['from_name']} <{cfg['user']}>"
    msg["To"]      = to_addr
    if text_body:
        msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))
    _tls_mode = cfg.get("tls", "starttls")
    # Port 465 → implicit SSL; port 587 (or anything else) → STARTTLS
    if cfg.get("port") == 465 or _tls_mode == "ssl":
        _tls_mode = "ssl"
    try:
        if _tls_mode == "ssl":
            import ssl as _ssl
            _ctx = _ssl.create_default_context()
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15, context=_ctx) as smtp:
                smtp.ehlo()
                smtp.login(cfg["user"], cfg["password"])
                smtp.sendmail(cfg["user"], to_addr, msg.as_string())
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                smtp.login(cfg["user"], cfg["password"])
                smtp.sendmail(cfg["user"], to_addr, msg.as_string())
    except smtplib.SMTPAuthenticationError:
        raise RuntimeError(
            "Gmail rejected the username or password. "
            "Make sure you are using a Gmail App Password (not your normal password). "
            "Generate one at: myaccount.google.com → Security → 2-Step Verification → App Passwords. "
            "Enter the 16-character code — spaces are OK."
        )
    except smtplib.SMTPConnectError as e:
        raise RuntimeError(f"Cannot connect to SMTP server {cfg['host']}:{cfg['port']} — {e}")
    except smtplib.SMTPRecipientsRefused:
        raise RuntimeError(f"Recipient address refused by server: {to_addr}")
    except smtplib.SMTPException as e:
        raise RuntimeError(f"SMTP error: {e}")
    log.info(f"Email sent to {to_addr}: {subject}")

# ──────────────────────────────────────────────────────────
#  HTML TEMPLATE
# ──────────────────────────────────────────────────────────
_STUDY_TIPS = {
    4: [
        ("📋", "Plan your structure now", "Draft an outline today so you're not staring at a blank page tomorrow."),
        ("📚", "Review your lecture notes", "Re-read the relevant slides and highlight the key arguments or methods."),
        ("🧪", "Quiz yourself on the theory", "Testing your knowledge now helps you spot gaps before you start writing."),
    ],
    2: [
        ("✍️", "Get a first draft done", "Even a rough draft is better than nothing — you can polish later."),
        ("🔍", "Check the marking criteria", "Re-read the brief and rubric to make sure you're hitting every point."),
        ("💬", "Ask Akosotto for a quiz", "Use the quiz feature to test your understanding of the module topics."),
    ],
    1: [
        ("🚀", "Final checks before submit", "Proofread once, check references, and make sure the file format is correct."),
        ("📎", "Submit early if you can", "Submitting hours before midnight avoids last-minute technical issues."),
        ("🆘", "Need an extension?", "Email your tutor now if you're struggling — don't just miss the deadline."),
    ],
}

def _build_reminder_html(name: str, deadlines: list, days_before: int, unsubscribe_url: str = "") -> str:
    cfg   = _get_smtp_config()
    app_url = cfg.get("app_url", APP_URL)
    fname = name.split()[0]
    when  = "tomorrow" if days_before == 1 else f"in {days_before} days"
    rows  = ""
    for d in deadlines:
        rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #2a2f3e;font-weight:700;color:#e2e8f0">{d['module_code']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #2a2f3e;color:#e2e8f0">{d['title']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #2a2f3e;color:#94a3b8">{d['due_date']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #2a2f3e;color:#f18f01;font-weight:700">{d.get('weight_pct','?')}%</td>
        </tr>"""

    count   = len(deadlines)
    plural  = "deadline" if count == 1 else "deadlines"
    urgency = "#e74c3c" if days_before == 1 else ("#f59e0b" if days_before == 2 else "#f18f01")

    # Study tips block
    tips_html = ""
    tips = _STUDY_TIPS.get(days_before, _STUDY_TIPS[4])
    for icon, tip_title, tip_body in tips:
        tips_html += f"""
        <div style="display:flex;gap:12px;margin-bottom:14px;align-items:flex-start">
          <div style="width:34px;height:34px;background:rgba(241,143,1,.12);border-radius:8px;font-size:1.1rem;line-height:34px;text-align:center;flex-shrink:0">{icon}</div>
          <div>
            <div style="color:#e2e8f0;font-weight:700;font-size:.83rem;margin-bottom:2px">{tip_title}</div>
            <div style="color:#94a3b8;font-size:.79rem;line-height:1.5">{tip_body}</div>
          </div>
        </div>"""

    # Quiz CTA for each module
    quiz_btns = ""
    seen_codes = set()
    for d in deadlines:
        code = d.get("module_code", "")
        if code and code not in seen_codes:
            seen_codes.add(code)
            import urllib.parse
            q = urllib.parse.quote(f"quiz {code}")
            quiz_btns += f"""<a href="{app_url}/chat?q={q}" style="display:inline-block;margin:4px;background:#1c2333;border:1px solid #2a2f3e;color:#f18f01;padding:8px 14px;border-radius:8px;text-decoration:none;font-size:.78rem;font-weight:700">📝 Quiz me on {code}</a>"""

    unsub_link = (
        f'<br/><a href="{unsubscribe_url}" style="color:#4a5568;text-decoration:underline">Unsubscribe from reminders</a>'
        if unsubscribe_url else ""
    )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#0e1117;font-family:'Segoe UI',system-ui,sans-serif">
<div style="max-width:580px;margin:40px auto;background:#161b27;border-radius:16px;overflow:hidden;border:1px solid #2a2f3e">

  <!-- Header -->
  <div style="background:linear-gradient(135deg,#1c2333,#232b3e);padding:28px 32px;text-align:center">
    <div style="width:52px;height:52px;background:{urgency};border-radius:14px;margin:0 auto 12px;font-size:26px;line-height:52px;text-align:center">⏰</div>
    <h1 style="margin:0;color:#e2e8f0;font-size:1.4rem;font-weight:800">
      {count} {plural} due {when}
    </h1>
    <p style="margin:8px 0 0;color:#94a3b8;font-size:.88rem">Don't leave it to the last minute, {fname}!</p>
  </div>

  <!-- Body -->
  <div style="padding:28px 32px">

    <!-- Deadline table -->
    <table style="width:100%;border-collapse:collapse;background:#1c2333;border-radius:10px;overflow:hidden;margin-bottom:24px">
      <thead>
        <tr style="background:#232b3e">
          <th style="padding:10px 12px;text-align:left;font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em">Module</th>
          <th style="padding:10px 12px;text-align:left;font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em">Assessment</th>
          <th style="padding:10px 12px;text-align:left;font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em">Due Date</th>
          <th style="padding:10px 12px;text-align:left;font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em">Weight</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>

    <!-- Study tips -->
    <div style="margin-bottom:24px">
      <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:.07em;color:#94a3b8;font-weight:600;margin-bottom:12px">📖 Study Tips for Right Now</div>
      {tips_html}
    </div>

    <!-- Quiz CTAs -->
    {f'''<div style="margin-bottom:24px;padding:16px;background:rgba(241,143,1,.06);border:1px solid rgba(241,143,1,.15);border-radius:10px">
      <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:.07em;color:#94a3b8;font-weight:600;margin-bottom:10px">🧠 Test Your Knowledge</div>
      <div style="font-size:.8rem;color:#94a3b8;margin-bottom:10px">Quiz yourself on each module before you submit — it's the fastest way to spot gaps.</div>
      <div>{quiz_btns}</div>
    </div>''' if quiz_btns else ''}

    <!-- Late policy -->
    <div style="margin-bottom:24px;padding:14px 16px;background:rgba(241,143,1,.08);border:1px solid rgba(241,143,1,.2);border-radius:10px;font-size:.82rem;color:#94a3b8;line-height:1.6">
      💡 <strong style="color:#f18f01">Late policy reminder:</strong> Submissions ≤7 days late are capped at 40%. After 7 days = 0%.
    </div>

    <!-- CTA button -->
    <div style="text-align:center;margin-top:20px">
      <a href="{app_url}/chat" style="display:inline-block;background:linear-gradient(135deg,#f18f01,#d47e00);color:#fff;padding:12px 32px;border-radius:10px;text-decoration:none;font-weight:700;font-size:.9rem">
        Open Akosotto →
      </a>
    </div>
  </div>

  <!-- Footer -->
  <div style="padding:16px 32px;border-top:1px solid #2a2f3e;text-align:center;font-size:.73rem;color:#4a5568">
    Akosotto — AI Study Buddy for University of Northampton<br/>
    You're receiving this because you opted in to deadline reminders when you registered.
    {unsub_link}
  </div>
</div>
</body>
</html>"""

# ──────────────────────────────────────────────────────────
#  MAIN: CHECK & SEND REMINDERS
# ──────────────────────────────────────────────────────────
def check_and_send_reminders():
    """Called by the scheduler. Sends emails for 4/2/1 day reminders."""
    if not is_configured():
        log.debug("Email not configured — skipping reminder check.")
        return

    from database import get_deadlines_for_email_reminders, mark_email_reminder_sent

    total_sent = 0
    for days in [4, 2, 1]:
        try:
            rows = get_deadlines_for_email_reminders(days)
        except Exception as e:
            log.error(f"DB error getting reminders for {days}d: {e}")
            continue

        # Group by user
        users: dict = {}
        for r in rows:
            uid = r["user_id"]
            if uid not in users:
                users[uid] = {"name": r["name"], "email": r["email"], "deadlines": []}
            users[uid]["deadlines"].append(r)

        for uid, data in users.items():
            try:
                count   = len(data["deadlines"])
                plural  = "deadline" if count == 1 else "deadlines"
                when    = "tomorrow" if days == 1 else f"in {days} days"
                subject = f"⏰ Reminder: {count} {plural} due {when} — Akosotto"
                unsub   = _unsub_url(uid)
                html    = _build_reminder_html(data["name"], data["deadlines"], days, unsub)
                send_email(data["email"], subject, html)
                for d in data["deadlines"]:
                    mark_email_reminder_sent(uid, d["deadline_id"], days)
                total_sent += 1
            except Exception as e:
                log.error(f"Failed to send reminder email to user {uid}: {e}")

    log.info(f"Reminder run complete — {total_sent} emails sent.")
    return total_sent
