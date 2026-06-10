"""
Akosotto — Background Scheduler
Runs the email reminder check every hour in a daemon thread.
"""
import threading, time, logging

log = logging.getLogger("ako.scheduler")
_started = False

def _loop(interval_secs: int):
    # Wait one cycle before first run (let Flask finish starting up)
    time.sleep(60)
    while True:
        try:
            from mailer import check_and_send_reminders
            check_and_send_reminders()
        except Exception as e:
            log.error(f"Scheduler error: {e}")
        time.sleep(interval_secs)

def start(interval_secs: int = 3600):
    """Start the background scheduler thread. Safe to call multiple times."""
    global _started
    if _started:
        return
    _started = True
    t = threading.Thread(target=_loop, args=(interval_secs,), daemon=True, name="ako-scheduler")
    t.start()
    log.info(f"Email scheduler started (every {interval_secs}s).")
