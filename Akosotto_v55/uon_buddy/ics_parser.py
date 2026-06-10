"""
UON Buddy — .ics (iCalendar) Timetable Parser
Parses NILE-exported timetable files into structured day/time events.
No external libraries needed — pure Python.
"""
import re
from datetime import datetime, timezone

DAYS = {0:"Monday",1:"Tuesday",2:"Wednesday",3:"Thursday",4:"Friday",5:"Saturday",6:"Sunday"}

def _parse_dt(val: str):
    """Parse DTSTART/DTEND values: YYYYMMDDTHHMMSSZ or YYYYMMDD"""
    val = val.split(";")[-1]  # strip TZID= param if present
    val = val.strip().replace("Z","")
    fmts = ["%Y%m%dT%H%M%S", "%Y%m%dT%H%M", "%Y%m%d"]
    for fmt in fmts:
        try: return datetime.strptime(val, fmt)
        except: pass
    return None

def parse_ics(content: str) -> list:
    """
    Parse .ics file content and return list of weekly recurring events.
    Each event: { day, start_time, end_time, summary, location }
    Filters to weekday academic events only (Mon-Fri).
    """
    events = []
    in_event = False
    current = {}

    for raw_line in content.splitlines():
        line = raw_line.strip()

        # Handle line folding (lines starting with space/tab continue previous)
        if raw_line.startswith((' ', '\t')) and current:
            last_key = list(current.keys())[-1]
            current[last_key] = current[last_key] + line
            continue

        if line == "BEGIN:VEVENT":
            in_event = True; current = {}
        elif line == "END:VEVENT" and in_event:
            in_event = False
            ev = _process_event(current)
            if ev: events.append(ev)
        elif in_event and ":" in line:
            key, _, val = line.partition(":")
            key = key.split(";")[0].upper()  # strip params
            current[key] = val

    # Remove duplicates (same day+time+summary)
    seen = set()
    unique = []
    for e in events:
        k = (e["day"], e["start_time"], e["summary"][:20])
        if k not in seen:
            seen.add(k); unique.append(e)

    return sorted(unique, key=lambda e: (
        ["Monday","Tuesday","Wednesday","Thursday","Friday"].index(e["day"]) if e["day"] in ["Monday","Tuesday","Wednesday","Thursday","Friday"] else 9,
        e["start_time"]
    ))

def _extract_lecturer_from_description(desc: str) -> str:
    """
    Parse lecturer/staff name from ICS DESCRIPTION field.
    Handles patterns like:
      Staff: MU Mu
      Lecturer: Dr Smith
      Tutor: Jane Doe
    Stores the raw name as-is (title-cased); _fmt_slot in chatbot.py will
    always prefer the canonical name from module_leaders over this value.
    """
    if not desc:
        return ""
    m = re.search(r'(?:Staff|Lecturer|Tutor|Taught by)[:\s]+([A-Za-z][A-Za-z\s\-\.]+?)(?:\\n|$)', desc, re.I)
    if not m:
        return ""
    name = m.group(1).strip().rstrip('\\')
    # Just normalise case — don't attempt first/last name reversal since
    # MyTimetable exports are inconsistent (some FIRSTNAME Lastname, some LASTNAME Firstname)
    return " ".join(p.title() for p in name.split())


def _process_event(ev: dict):
    summary  = ev.get("SUMMARY","Unknown Session").strip()
    location = ev.get("LOCATION","").strip()
    dtstart  = _parse_dt(ev.get("DTSTART","") or ev.get("DTSTART;VALUE=DATE",""))
    dtend    = _parse_dt(ev.get("DTEND","")   or ev.get("DTEND;VALUE=DATE",""))

    if not dtstart: return None

    # Only weekdays
    if dtstart.weekday() > 4: return None

    # Skip all-day events (no time component means 00:00)
    if dtstart.hour == 0 and dtstart.minute == 0 and not ev.get("DTSTART","").endswith("T000000"):
        if "T" not in ev.get("DTSTART",""): return None

    day = DAYS[dtstart.weekday()]
    start_time = dtstart.strftime("%H:%M")
    end_time   = dtend.strftime("%H:%M") if dtend else dtstart.strftime("%H:%M")

    # Skip events that look like all-day (start == midnight, end == midnight)
    if start_time == "00:00" and end_time == "00:00":
        return None

    # Extract module codes from raw summary BEFORE cleaning (e.g. [CSY2088])
    raw_codes = list({c.upper() for c in re.findall(r'\b([A-Z]{2,4}\d{4})\b', summary.upper())})

    # Clean up summary (remove codes like [CSY2088] etc)
    summary = re.sub(r'\s*\[.*?\]\s*', ' ', summary).strip()
    summary = re.sub(r'\s+', ' ', summary)

    # Also capture codes still visible in the cleaned summary (manual entries)
    raw_codes += [c.upper() for c in re.findall(r'\b([A-Z]{2,4}\d{4})\b', summary.upper())
                  if c.upper() not in raw_codes]

    # Extract lecturer from DESCRIPTION field (e.g. "Staff: MU Mu")
    lecturer = _extract_lecturer_from_description(ev.get("DESCRIPTION",""))

    return {
        "day": day,
        "start_time": start_time,
        "end_time": end_time,
        "summary": summary or "Session",
        "location": location or "See NILE",
        "lecturer": lecturer,
        "_codes": raw_codes,   # extra field — used by upload_timetable to auto-add modules
    }


def parse_manual_timetable(text: str) -> list:
    """
    Parse plain-text timetable input from students.
    Accepts lines like:
      Monday 9am-10am Programming Lecture B204
      Tue 14:00-16:00 CSY2088 Group Project Lab
    """
    events = []
    day_map = {
        "mon":"Monday","tue":"Tuesday","wed":"Wednesday",
        "thu":"Thursday","fri":"Friday",
        "monday":"Monday","tuesday":"Tuesday","wednesday":"Wednesday",
        "thursday":"Thursday","friday":"Friday"
    }
    for line in text.splitlines():
        line = line.strip()
        if not line: continue
        parts = line.split()
        if len(parts) < 3: continue
        day_key = parts[0].lower().rstrip(',').rstrip('.')
        day = day_map.get(day_key)
        if not day: continue

        # Find time range
        time_part = parts[1] if len(parts) > 1 else ""
        times = re.findall(r'(\d{1,2}(?::\d{2})?(?:am|pm)?)', time_part, re.I)
        if len(times) >= 2:
            start = _normalize_time(times[0])
            end   = _normalize_time(times[1])
        elif "-" in time_part:
            sp = time_part.split("-")
            start = _normalize_time(sp[0])
            end   = _normalize_time(sp[1]) if len(sp)>1 else start
        else:
            start = end = _normalize_time(time_part)

        summary = " ".join(parts[2:]) if len(parts) > 2 else "Session"
        codes = list({c.upper() for c in re.findall(r'\b([A-Z]{2,4}\d{4})\b', summary.upper())})
        events.append({"day": day, "start_time": start, "end_time": end, "summary": summary, "location": "", "_codes": codes})

    return events

def _normalize_time(t: str) -> str:
    t = t.strip().lower()
    pm = "pm" in t; am = "am" in t
    t = re.sub(r'[apm]', '', t).strip()
    if ":" in t:
        h, m = t.split(":")
    else:
        h = t; m = "00"
    h = int(h); m = int(m)
    if pm and h != 12: h += 12
    if am and h == 12: h = 0
    return f"{h:02d}:{m:02d}"
