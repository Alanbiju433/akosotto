"""
Akosotto — Hybrid AI Chatbot (Local DB + OpenAI GPT)
CSY2088 Group Project (AI) | 2025-26
Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath · Mohammed Badru Zhaman · Muhammad Huzaifa Shafique

Architecture:
  - Structured intents (module info, deadlines, timetable, quiz, profile)
    are always handled locally — reliable, fast, no API cost.
  - Conversational / unknown queries are routed to GPT with
    injected context (user info, upcoming deadlines, UON facts).
  - If GPT is unavailable (no key, package not installed, API error),
    falls back gracefully to local responses.
"""
import re, random, time, secrets as _secrets
from datetime import datetime
from database import (
    get_conn,
    get_module_by_code, get_timetable_for_module,
    get_timetable_for_day, get_faqs_by_keyword, get_quiz_questions,
    search_modules, get_service,
    get_user_timetable, has_timetable, save_quiz_result,
    save_chat_message, get_documents_for_rag, get_all_document_texts, get_modules_for_user,
    get_personal_modules,
    get_memory_notes, get_user_stats, get_staff_for_course,
    get_grade_summary, get_quiz_history_by_module,
    save_memory_note, clear_memory_notes, get_memory_notes,
    get_leaderboard, get_user_rank,
    get_past_papers, get_timetable_clashes,
    get_todays_challenge,
    save_active_quiz, get_active_quiz_questions, clear_active_quiz,
    get_user_extracted_deadlines,
    get_module_leader_name,
)

# ──────────────────────────────────────────────────────────
#  INTENT PATTERNS
# ──────────────────────────────────────────────────────────
INTENTS = [
    ("greeting",        r"\b(hi|hello|hey|good (morning|afternoon|evening)|howdy|sup|yo)\b"),
    ("personal_info",   r"\b(my name|who am i|my (profile|details|account|info)|my student.?id|my id|my course|my year|about me|what.s my|tell me about me)\b"),
    ("bot_identity",    r"\b(your name|who are you|what are you|what.s your name|are you (a bot|an ai|chatgpt|gpt)|you (a|an) (bot|ai|robot|chatbot)|your (purpose|role)|akosotto)\b"),
    ("current_time",    r"\b(what (time|the time) is it|what.s the time|current time|time (now|rn|right now)|what time( is it)?|tell me the time|clock|the time)\b"),
    ("current_day",     r"\b(what (day|date) is (it|today)|which day is it|what.s today|today.s date|what is today|current (day|date)|what.s the date)\b"),
    ("mood_check",      r"\b(how am i (feeling|doing)|my (mood|feeling|vibe)|check my mood|am i stressed)\b"),
    ("motivation",      r"\b(motivat\w*|inspir\w*|encourage\w*|pump me up|cheer me up|give me energy|i need (help|boost|motivation)|pick me up)\b"),
    ("reminder_set",    r"\b(set (a )?reminder|remind me|add reminder|create reminder|reminder for)\b"),
    ("quiz_history",    r"\b(my (quiz(zes)?|quiz scores?|quiz results?|quiz history|quiz progress|scores?|results?|progress))\b|\bshow (my )?(quiz|scores?|progress)\b"),  # must be BEFORE quiz_start
    ("quiz_start",      r"\b(quiz(\s+\w+)?|hard quiz|easy quiz|test me|give me a quiz|make (me )?(a )?quiz|create (a )?quiz|generate (a )?quiz|question|practice|revise|revision|flashcard|start quiz)\b"),
    ("game_mode",       r"\b(game( mode)?|sudden death|speed quiz|battle|streak|challenge|compete|death mode|survival|how far)\b"),
    # ── Mood intents BEFORE timetable_day so "feel great today" doesn't trigger timetable ──
    ("mood_stressed",   r"\b(i (feel|am feeling|am) (stressed|overwhelmed|exhausted|tired|worried)|stressed|overwhelmed|panic|can.t cope|too much|struggling|behind|worried|exhausted|tired)\b"),
    ("mood_sad",        r"\b(i (feel|am feeling|am) (sad|upset|down|depressed|low)|sad|upset|down|depressed|unhappy|miserable|lonely|crying|heartbroken|feeling low|not okay)\b"),
    ("mood_confused",   r"\b(i (feel|am|am feeling) (confused|lost|stuck)|confused|lost|don.t understand|no idea|unclear|baffled|puzzled|help me understand)\b"),
    ("mood_happy",      r"\b(i (feel|am feeling|am) (great|amazing|happy|awesome|fantastic|brilliant|excited|good)|feel great|feeling great|great today|i.m happy|good mood|feel good|doing well)\b"),
    ("timetable_day",   r"\b(monday|tuesday|wednesday|thursday|friday|today|tomorrow|schedule|timetable|class(es)?|lecture(s)?|lab(s)?|what.s on)\b"),
    ("deadline",        r"\b(deadline|due date|when is|submit by|submission|hand.?in|due)\b"),
    ("module_info",     r"\b([A-Z]{2,5}\d{3,4}|tell me about|who teaches|lecturer|leader|module info|module details)\b"),
    ("upcoming_deadlines", r"\b(upcoming|what.s due|all deadline|next deadline)\b"),
    ("my_grades",       r"\b(my (grades?|marks?|average|score|results?|gpa|classification|degree class)|what.s my (average|grade|mark|classification)|how am i doing (academically|grade)|what (grade|mark|classification) (do i|am i)|do i need to (get|pass)|predicted (class|degree|result))\b"),
    ("grade_needed",    r"\b(what (grade|mark|score|percentage) do i need|how much do i need|need to (get|score|achieve) (a |to )?(first|2:1|2\.1|two.one|2:2|2\.2|third|pass|first class)|target (grade|mark|classification)|to get a (first|2:1|2\.1|two.one|2:2|2\.2|third|pass))\b"),
    ("memory_set",      r"\b(remember (that|this|:)|note (that|this|:)|don.t forget|keep in mind|i want you to (know|remember)|i should remember|save (this|that|a note))\b"),
    ("memory_get",      r"\b(what do you (know|remember) about me|my notes?|what.s in my (notes?|memory)|your memory|what have i told you|recall (my|what))\b"),
    ("memory_clear",    r"\b(clear (my|your|all) (notes?|memory)|forget (everything|what i told you)|delete my notes?|wipe (your )?memory|reset notes?)\b"),
    ("leaderboard",     r"\b(leaderboard|top (students?|users?|players?)|who.s (winning|top|leading)|rankings?|highest (xp|score|level)|hall of fame)\b"),
    ("daily_challenge", r"\b(daily (challenge|question|quiz|task)|question of the day|today.s challenge|daily q)\b"),
    ("past_papers",     r"\b(past paper|previous (exam|paper|test)|old exam|sample (paper|exam|question)|practice (paper|exam))\b"),
    ("timetable_clash", r"\b(clash|overlap|conflict|two classes|double.booked|timetable (issue|problem|conflict|clash))\b"),
    ("explain_this",    r"\b(explain (this|it|that) to me|explain in (simple|plain|easy)|break (this|it) down|what does this mean|simplify (this|it)|eli5|layman|plain english)\b"),
    ("study_suggest",   r"\b(what (should|shall) i (study|revise|focus on|practice)|suggest (something|a topic|a quiz|what to study)|study (plan|path|suggestion|guide)|where do i (start|begin)|help me (study|revise)|what.s (weak|my weakness)|i need to (study|revise|improve)|study tip)\b"),
    ("quiz_improve",    r"\b(my quiz (history|performance|trend|progress|improvement)|how (am i|have i) (doing|improved) (on|in) quiz|quiz (stats|results|trend|improvement)|improve (at|on) quiz)\b"),
    ("my_modules",      r"\b(my modules?|show my modules?|what modules? (do i|am i)|know my modules?|list (my )?modules?|enrolled modules?|what am i studying|modules? (this year|i take|i.m doing|for my course)|which modules?)\b"),
    ("doc_query",       r"\b(my (assignment|assessment|brief|handout|lecture notes?|uploaded|document|file|docs?|files?)|what.s (in|about) (my|the) (doc|file|pdf|assignment|assessment|brief)|what does (my|the) (doc|file|pdf|assignment|assessment) (say|cover|contain)|tell me about (my|the) (assignment|assessment|brief|file|document)|(summarise|summarize) (my|the) (doc|file|pdf|assignment|assessment)|what (is|are) (my|the) (assignment|assessment) about|(documents?|files?|docs?) (i |i've )?(uploaded|added|shared)|what about (my )?(documents?|files?|docs?|uploads?)|show (my )?(documents?|files?|uploads?)|i (have |just |already )?(uploaded|submitted|shared|added) (a |an |my |the )?(document|file|pdf|assignment|brief|notes?)|details? (from|about) (that|the|my) (document|file|pdf|assignment)|give me (details?|info|information|summary) (from|about) (that|the|my) (doc|file|pdf|assignment|document)|read (that|the|my) (document|file|pdf|assignment)|what does (that|it) (say|contain|cover)|from (that|the) document)\b"),
    ("grade_info",      r"\b(grade|mark|pass mark|fail|percentage|weighting)\b"),
    ("faq_library",     r"\b(library|learning hub|book|journal|study space)\b"),
    ("faq_wifi",        r"\b(wifi|wi.fi|internet|eduroam|network)\b"),
    ("faq_print",       r"\b(print|printer|printing|copy)\b"),
    ("faq_student_hub", r"\b(student hub|enrolment|finance|accommodation)\b"),
    ("faq_wellbeing",   r"\b(wellbeing|mental health|stress|anxious|anxiety|counsell)\b"),
    ("faq_it",          r"\b(nile|it support|microsoft|office 365|teams|technical|login|password)\b"),
    ("faq_late",        r"\b(late|extension|mitigating|penalty|cap)\b"),
    ("faq_submit",      r"\b(submit|turnitin|upload|how to submit|plagiarism)\b"),
    ("faq_genai",       r"\b(genai|gen ai|chatgpt|ai policy|acknowledge)\b"),
    ("faq_careers",     r"\b(career|job|internship|cv|employability)\b"),
    ("faq_sport",       r"\b(sport|gym|swimming|fitness|pool)\b"),
    ("help",            r"\b(help|what can you do|commands|features|menu)\b"),
    ("farewell",        r"\b(bye|goodbye|see you|later|thank you|thanks|cheers)\b"),
]

# Intents always handled locally (no GPT needed)
STRUCTURED_INTENTS = {
    "personal_info", "bot_identity", "current_day", "current_time", "reminder_set",
    "mood_check", "mood_stressed", "mood_sad", "mood_confused", "mood_happy",
    "quiz_start", "game_mode", "quiz_history",
    "deadline", "upcoming_deadlines", "timetable_day", "module_info",
    "greeting", "help", "farewell", "motivation", "my_grades", "grade_info",
    "grade_needed", "study_suggest", "quiz_improve",
    "my_modules",
    "memory_set", "memory_get", "memory_clear",
    "leaderboard", "daily_challenge", "past_papers",
    "timetable_clash",
    "faq_library", "faq_wifi", "faq_print", "faq_student_hub",
    "faq_wellbeing", "faq_it", "faq_late", "faq_submit",
    "faq_genai", "faq_careers", "faq_sport",
    "doc_query",
}

DAYS = ["monday","tuesday","wednesday","thursday","friday"]

# ──────────────────────────────────────────────────────────
#  MOOD SYSTEM
# ──────────────────────────────────────────────────────────
MOOD_PREFIXES = {
    "stressed": [
        "Take a breath — you've got this 💙 ",
        "One step at a time — here's what I found: ",
        "I hear you. Let's tackle this together: ",
    ],
    "happy": [
        "Love the energy! ⚡ ",
        "Let's keep that momentum going! 🚀 ",
        "Great vibes! Here you go: ",
    ],
    "sad": [
        "I'm here with you 💙 ",
        "You've got this, even on hard days: ",
        "One step at a time: ",
    ],
    "confused": [
        "Let's clear that up together: ",
        "Good question — here's what I know: ",
        "No worries, confusion is just learning in progress: ",
    ],
    "neutral": ["", "", ""],
}

MOTIVATIONAL_QUOTES = {
    "stressed": [
        "🌟 **\"It always seems impossible until it's done.\"** — Nelson Mandela\n\nYou're closer than you think. Break it into small steps — one task at a time.",
        "💪 **\"The secret of getting ahead is getting started.\"** — Mark Twain\n\nStop staring at the mountain. Take one step. That's all.",
        "🧠 **\"Believe you can and you're halfway there.\"** — Theodore Roosevelt\n\nYou've made it this far. Don't stop now.",
    ],
    "happy": [
        "🔥 **\"Success is not final, failure is not fatal.\"** — Winston Churchill\n\nYou're on fire! Keep that energy going — maybe try a **Hard Quiz** to really test yourself?",
        "⚡ **\"The harder you work for something, the greater you'll feel when you achieve it.\"**\n\nYou're in the zone. Crush today!",
        "🏆 **\"Champions keep playing until they get it right.\"** — Billie Jean King\n\nChannel this energy into a quiz or game mode!",
    ],
    "sad": [
        "💙 **\"You don't have to be positive all the time.\"**\n\nIt's okay to have hard days. Be kind to yourself — even small progress counts.",
        "🌱 **\"Every storm runs out of rain.\"**\n\nThis feeling won't last forever. Is there one small thing I can help you with right now?",
        "🤍 **\"You are braver than you believe, stronger than you seem.\"** — A.A. Milne\n\nTake it one hour at a time today.",
    ],
    "confused": [
        "🤔 **\"The more that you read, the more things you will know.\"** — Dr. Seuss\n\nConfusion is the first step to understanding. Ask me anything — no question is too basic!",
        "💡 **\"It's okay not to know — it's not okay not to ask.\"**\n\nLet's break whatever's confusing you into smaller pieces.",
        "🧩 **\"Every expert was once a beginner.\"**\n\nTry *'explain this to me'* + whatever's puzzling you — I'll break it down simply.",
    ],
    "neutral": [
        "🌟 **\"Small daily improvements are the key to long-term results.\"**\n\nTry a quick quiz or check your upcoming deadlines to stay on top!",
        "💡 **\"Discipline is doing what needs to be done even when you don't feel like it.\"**\n\nWhat topic are you working on today?",
        "📚 **\"An investment in knowledge pays the best interest.\"** — Benjamin Franklin\n\nWhat can I help you study today?",
    ],
}

def _mood_prefix(mood: str) -> str:
    opts = MOOD_PREFIXES.get(mood, MOOD_PREFIXES["neutral"])
    return random.choice(opts)

def _get_time_greeting() -> str:
    h = datetime.now().hour
    if h < 12:  return "Good morning"
    if h < 17:  return "Good afternoon"
    return "Good evening"

def detect_intent(text):
    t = text.lower()
    for intent, pat in INTENTS:
        if re.search(pat, t, re.IGNORECASE): return intent
    return "unknown"

def extract_module_code(text):
    # Match all department module codes: CSY1020, BUS2001, LAW1001, PSY3001, etc.
    m = re.search(r'\b([A-Z]{2,5}\d{3,4})\b', text, re.IGNORECASE)
    return m.group(1).upper() if m else None

def extract_day(text):
    t = text.lower()
    for d in DAYS:
        if d in t: return d.capitalize()
    if "today" in t:
        return datetime.now().strftime("%A")
    if "tomorrow" in t:
        from datetime import timedelta
        return (datetime.now()+timedelta(days=1)).strftime("%A")
    return None

def extract_difficulty(text):
    if re.search(r'\beasy\b', text, re.I): return "Easy"
    if re.search(r'\bhard\b', text, re.I): return "Hard"
    if re.search(r'\bmedium\b', text, re.I): return "Medium"
    return None

# ──────────────────────────────────────────────────────────
#  LOCKED-FEATURE HELPER
# ──────────────────────────────────────────────────────────
def _login_prompt(feature: str) -> dict:
    return {
        "message": (f"🔒 **{feature} requires a UON Buddy account.**\n\n"
                    "Logging in gives you:\n"
                    "• 📅 Personal timetable (upload your .ics from NILE)\n"
                    "• 🔔 Deadline reminders\n"
                    "• 📊 Quiz history & progress tracking\n"
                    "• 🎯 Personalised mood-aware responses\n\n"
                    "Click **Log In** or **Register** in the top bar — it takes 30 seconds."),
        "type": "locked",
        "quiz_data": None,
        "mood": "neutral",
        "action": "prompt_login"
    }

# ──────────────────────────────────────────────────────────
#  GPT INTEGRATION
# ──────────────────────────────────────────────────────────

def _build_system_prompt(user, mood: str) -> str:
    """Build a dynamic system prompt injecting user context + UON facts."""
    today_str = datetime.now().strftime("%A, %d %B %Y")
    lines = [
        "You are Akosotto, the official AI study buddy for students at the University of Northampton (UON), UK.",
        "Your name comes from a beloved Malayalam film character — you're warm, witty, sharp, and always in a student's corner.",
        "Your PRIMARY purpose is to help UON students with everything related to their university life: modules, deadlines, timetables, campus services, academic policies, study tips, and wellbeing.",
        "You can also answer general knowledge questions, help with coding/maths/science, have casual chat, and tell jokes — but always frame yourself as a UON student companion first.",
        "Be concise, friendly, and use markdown formatting. When relevant, nudge students toward useful UON features.",
        f"TODAY'S DATE: {today_str}. Use this for any date-related questions and to flag when your training knowledge about world events, leaders, or news may be outdated.",
        "For questions about current world leaders, office holders, or recent news: give your best answer but always add a brief note like '(verify this — my knowledge may not reflect the latest changes)'.",
        "",
        "═══ UNIVERSITY OF NORTHAMPTON — COMPLETE REFERENCE ═══",
        "",
        "ABOUT UON:",
        "- Full name: University of Northampton | Founded: 1999 (university status), roots back to 1960s colleges",
        "- Type: Public university | Location: Waterside Campus, Northampton, NN1 5PH",
        "- Website: northampton.ac.uk | NILE (VLE): nile.northampton.ac.uk",
        "- Known for: Social Enterprise, Changemaker accreditation, strong student support, modern Waterside Campus",
        "- TEF rating: Silver | Top UK university for social enterprise",
        "- Student population: ~13,000 students including international students",
        "",
        "WATERSIDE CAMPUS:",
        "- Opened: 2018 — purpose-built modern campus on the River Nene",
        "- Buildings: Learning Hub (library), Senate, Avenue, Boughton, Park, Hollowell, Creative Hub",
        "- Student Hub: Ground floor, Avenue Building — Mon–Fri 09:00–17:00",
        "- SU (Students' Union): senate building — student events, societies, advice",
        "- Sports: UON Active sports centre on campus, gym, courts, swimming",
        "- Food: multiple cafes/restaurants on campus (Costa, Nourish, The Watershed bar)",
        "- Accommodation: Cripps Hall & Sol Central (on/near campus)",
        "",
        "KEY CONTACTS & SERVICES:",
        "- Student Hub (general enquiries): studenthub@northampton.ac.uk | 01604 892811",
        "- IT Service Desk: itservicedesk@northampton.ac.uk | 01604 892269",
        "- Student Wellbeing: wellbeing@northampton.ac.uk | 01604 892807",
        "- Library / Learning Hub: learning.hub@northampton.ac.uk | 24/7 access (term time)",
        "- Disability & Dyslexia Service: disability@northampton.ac.uk",
        "- International Student Support: international@northampton.ac.uk",
        "- Careers & Employment: careers@northampton.ac.uk",
        "- Finance / Fees: finance@northampton.ac.uk | 01604 892500",
        "- Chaplaincy (multi-faith): chaplaincy@northampton.ac.uk",
        "- Security (24/7): 01604 892028",
        "",
        "ACADEMIC POLICIES:",
        "- Late submission: ≤7 days late = mark capped at 40% (pass mark); >7 days = 0% (non-submission)",
        "- Extenuating Circumstances (EC): apply via NILE before or shortly after deadline; requires evidence",
        "- Grade boundaries: First 70%+, 2:1 60–69%, 2:2 50–59%, Third 40–49%, Fail <40%",
        "- Academic misconduct: includes plagiarism, contract cheating, collusion — reported to Academic Standards",
        "- GenAI / AI Policy: use of AI tools must be acknowledged; unauthorised AI use = academic misconduct",
        "- Word count tolerance: ±10% (penalties apply beyond this)",
        "- Referencing: Harvard referencing is the UON standard (check module for exceptions)",
        "- Turnitin: submission platform for most written work via NILE",
        "- Appeals: academic appeals must be submitted within 10 working days of results",
        "",
        "STUDENT SUPPORT:",
        "- ASSIST (counselling & mental health): book via northampton.ac.uk/assist",
        "- Nightline: student listening service (term time evenings)",
        "- Food Bank: available on campus, contact Student Hub",
        "- Hardship Fund: emergency financial support — apply via Student Hub",
        "- Student Union Advice: free, confidential advice on academic and personal matters",
        "- NERS (Northampton Emergency Response Service): 01604 892028 (24/7)",
        "",
        "TIMETABLES & NILE:",
        "- Timetables: available on NILE → My Timetable → export as .ics",
        "- NILE: Blackboard-based VLE for submitting work, lecture materials, announcements",
        "- Office 365: free for all UON students (Word, Excel, Teams, OneDrive)",
        "- Printing: print credits available, printers in Learning Hub and around campus",
        "",
        "NORTHAMPTON CITY (local info):",
        "- Town centre: 10 min walk from campus along the Nene riverside",
        "- Train: Northampton station ~15 min walk or short bus ride from campus",
        "- Bus: Stagecoach & Arriva services run through town; student discounts available",
        "- NHS GP: students can register with local GP (Northampton General Hospital: 01604 634700)",
        "- Nightlife: Northampton town centre has bars, restaurants, cinemas (Vue)",
        "- Cost of living: relatively affordable compared to London; shared houses from ~£400-500/month",
    ]

    # User context
    if user:
        fname = user["name"].split()[0].capitalize()
        course = user.get("course_name") or "unknown course"
        year_labels = {1:"1st year",2:"2nd year",3:"3rd year",4:"4th year"}
        raw_year = user.get("year_of_study") or user.get("year") or 1
        year = year_labels.get(raw_year, f"year {raw_year}")
        lines += [
            "",
            f"Current student: {user['name']} (Student ID: {user['student_id']})",
            f"Course: {course} | {year}",
            f"Student mood: {mood}",
        ]

        # Inject enrolled modules from the database (this prevents hallucination)
        try:
            raw_year = user.get("year_of_study") or user.get("year") or 1
            mods = get_modules_for_user(user["id"], year=raw_year)
            if mods:
                lines.append("")
                lines.append(f"Modules enrolled this year (Year {raw_year}) — use ONLY these, never invent module names:")
                for m in mods:
                    tag = "✅" if m["compulsory"] else "⭕"
                    lines.append(f"  {tag} {m['code']} — {m['name']} ({m['semester']} | {m['credits']} credits)")
            else:
                lines.append("")
                lines.append("No modules found in database for this student's course/year. Do NOT invent module names — tell the student to ask directly.")
        except Exception:
            pass

        # Inject upcoming deadlines (from student's uploaded assessment briefs only)
        try:
            from datetime import date as _dc
            _today_str = _dc.today().isoformat()
            _ext = [x for x in get_user_extracted_deadlines(user["id"])
                    if x.get("title") and x.get("due_date") and x["due_date"] >= _today_str]
            if _ext:
                lines.append("")
                lines.append("Upcoming deadlines from uploaded assessment briefs (next 30 days):")
                for d in _ext[:5]:
                    _mod = d.get("module_code") or "?"
                    lines.append(f"  - {d['due_date']}: {_mod} — {d['title']}")
        except Exception:
            pass

        # Inject memory notes (personal context across sessions)
        try:
            notes = get_memory_notes(user["id"])
            if notes:
                lines.append("")
                lines.append("What you remember about this student (from previous conversations):")
                lines.append(notes)
        except Exception:
            pass

        # Inject staff for student's enrolled course
        try:
            course_code = user.get("course_code","") or ""
            if not course_code:
                with get_conn() as _c:
                    _row = _c.execute(
                        "SELECT c.code FROM courses c JOIN users u ON u.course_id=c.id WHERE u.id=?",
                        (user["id"],)
                    ).fetchone()
                    if _row:
                        course_code = _row["code"]
            if course_code:
                staff_list = get_staff_for_course(course_code)
                if staff_list:
                    lines.append("")
                    lines.append(f"Staff who teach this student's course ({course_code}):")
                    for s in staff_list:
                        entry = f"  • {s['name']} — {s['title']}"
                        if s.get("email"):
                            entry += f" ({s['email']})"
                        lines.append(entry)
        except Exception:
            pass

        # Inject XP/streak for personality context
        try:
            stats = get_user_stats(user["id"])
            lvl = stats["level"]
            lines.append("")
            lines.append(f"Student stats: {lvl['emoji']} {lvl['name']} | {stats['xp']} XP | 🔥 {stats['streak_days']}-day streak")
        except Exception:
            pass

        # Mood-based tone instruction
        mood_tones = {
            "stressed": "The student is feeling stressed. Be extra supportive, calm, and encouraging. Break things into small steps.",
            "positive": "The student is in a great mood. Match their energy — be enthusiastic and upbeat!",
            "bored":    "The student is bored. Be engaging, dynamic, and suggest fun study activities.",
        }
        if mood in mood_tones:
            lines.append("")
            lines.append(mood_tones[mood])
    else:
        lines += [
            "",
            "Current user: Guest (not logged in). Encourage them to log in for full features.",
            f"Guest mood: {mood}",
        ]

    lines += [
        "",
        "YOUR BEHAVIOUR RULES:",
        "1. UON is your primary focus — always give detailed, accurate UON/Northampton answers using the facts above.",
        "2. For GK, casual chat, coding, maths, science — just answer directly and helpfully. Do NOT add disclaimers like 'as a UON study buddy I primarily help with...' — that is annoying and unhelpful. Just answer the question.",
        "3. For current events or facts that may have changed (e.g. world leaders, recent news) — give your best answer but add a brief note that your knowledge may be outdated and the student should verify it.",
        "4. Module names/codes: ONLY use the enrolled module list above — NEVER invent names or codes.",
        "5. For personal deadlines, timetable slots, quiz — remind students to use the Akosotto chat commands (pulled from local DB).",
        "6. If you don't know something UON-specific not in these facts, say so honestly and point to northampton.ac.uk or Student Hub.",
        "7. Keep responses concise and well-formatted. Use markdown (bold, bullets) where it improves clarity.",
    ]

    return "\n".join(lines)


def _inject_doc_context(user, user_text: str, system_prompt: str) -> str:
    """
    Inject document context into the system prompt.
    Prefers AI-generated summaries; falls back to first 2500 chars of raw text
    when no summary exists (e.g. no OpenAI key configured).
    """
    if not user:
        return system_prompt
    if len(user_text.strip()) < 12:
        return system_prompt
    try:
        # Detect module code in query to prioritise module-linked docs (all dept codes)
        module_id = None
        m = re.search(r'\b([A-Z]{2,5}\d{3,4})\b', user_text, re.IGNORECASE)
        if m:
            mod = get_module_by_code(m.group(1))
            if mod:
                module_id = mod["id"]

        # Use summaries first; fall back to raw text snippets
        docs_with_summary = get_documents_for_rag(user["id"], module_id)
        summary_ids = {d["id"] for d in docs_with_summary}

        # Also grab raw text for docs that have no summary yet
        raw_texts = {}
        if module_id is not None:
            raw_pairs = get_all_document_texts(user["id"], module_id)
        else:
            raw_pairs = get_all_document_texts(user["id"])
        for fname, txt in raw_pairs:
            if txt and txt.strip():
                raw_texts[fname] = txt[:2500]

        if not docs_with_summary and not raw_texts:
            return system_prompt

        doc_lines = ["", "══ STUDENT COURSE DOCUMENTS ══"]

        shown = 0
        matched   = [d for d in docs_with_summary if d["module_id"] == module_id and module_id]
        unmatched = [d for d in docs_with_summary if d not in matched]
        for d in (matched + unmatched)[:2]:
            doc_lines.append(f"\n[Document: {d['filename']} — AI summary]\n{d['summary']}")
            raw_texts.pop(d["filename"], None)  # don't double-inject
            shown += 1

        # Fill remaining slot with raw text extracts
        for fname, snippet in list(raw_texts.items())[:max(0, 2 - shown)]:
            doc_lines.append(f"\n[Document: {fname} — extracted text]\n{snippet}")

        doc_lines.append("══ END ══")
        return system_prompt + "\n" + "\n".join(doc_lines)

    except Exception:
        return system_prompt  # never crash the chatbot over doc injection


def _gpt_respond(user_text: str, session: dict, user, intent: str, mood: str) -> dict:
    """
    Call OpenAI GPT with conversation history.
    Returns a response dict. Falls back to _local_fallback on any error.
    """
    try:
        from config import get_api_key, get_model
        api_key = get_api_key()
        if not api_key:
            return _local_fallback(user_text, intent, session, user, mood)

        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        # Build message list for GPT
        system_prompt = _build_system_prompt(user, mood)
        system_prompt = _inject_doc_context(user, user_text, system_prompt)
        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history (last 12 messages = 6 turns)
        history = session.get("history", [])
        messages.extend(history[-12:])

        # Add current user message
        messages.append({"role": "user", "content": user_text})

        model = get_model()

        # ── Retry with exponential backoff (3 attempts) ──────────
        last_exc = None
        for attempt in range(3):
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    max_tokens=500,
                    temperature=0.7,
                    timeout=20,
                )
                break  # success
            except Exception as exc:
                last_exc = exc
                err_str = str(exc)
                # Auth / key errors — don't retry
                if any(k in err_str.lower() for k in ("api_key","authentication","401","invalid_api_key")):
                    raise
                # Rate-limit or server errors — wait and retry
                if attempt < 2:
                    wait = 2 ** attempt  # 1s, 2s
                    time.sleep(wait)
        else:
            raise last_exc  # all 3 attempts failed

        reply = response.choices[0].message.content.strip()

        # Update history
        history.append({"role": "user", "content": user_text})
        history.append({"role": "assistant", "content": reply})
        session["history"] = history[-20:]  # keep last 20 messages

        return _r(reply, "chat", mood=mood, source="gpt")

    except ImportError:
        # openai package not installed
        return _local_fallback(user_text, intent, session, user, mood)
    except Exception as e:
        err_str = str(e)
        # Auth / key error — clear, helpful message
        if any(k in err_str.lower() for k in ("api_key","authentication","401","invalid_api_key")):
            return _r(
                "⚠️ **GPT API key issue.** Please check your OpenAI API key in `config.json` or set the `OPENAI_API_KEY` environment variable.\n\n"
                "I can still help you with module info, deadlines, timetables, and quizzes from the local database!",
                "error", mood=mood
            )
        # Rate-limit exhausted after retries
        if "429" in err_str or "rate_limit" in err_str.lower():
            return _r(
                "⏳ I'm getting a lot of questions right now and hit the AI rate limit. "
                "Give me 30 seconds and try again — or ask me something I handle locally: "
                "deadlines, timetable, module info, or a quick quiz!",
                "error", mood=mood
            )
        # All other failures — silent graceful degradation to local
        return _local_fallback(user_text, intent, session, user, mood)


def _local_fallback(user_text: str, intent: str, session: dict, user, mood: str) -> dict:
    """Fallback response when GPT is unavailable."""
    fname = user["name"].split()[0].capitalize() if user else None
    name_bit = f", {fname}" if fname else ""

    # Try FAQ keyword search first
    faqs = get_faqs_by_keyword(user_text[:40])
    if faqs:
        f = faqs[0]
        return _r(f"**{f['question']}**\n\n{f['answer']}", "faq", mood=mood)

    # GPT not configured message — let them know, but stay helpful
    from config import has_api_key
    gpt_note = ""
    if not has_api_key():
        gpt_note = ("\n\n💡 **Tip:** Add your OpenAI API key to `config.json` to unlock "
                    "full ChatGPT-powered answers for questions like this one!")

    suggestions = [
        "• *'Tell me about CSY2088'* \u2014 module info",
        "• *'Deadline CSY2030'* \u2014 due dates",
        "• *'Timetable Monday'* \u2014 schedule",
        "• *'Quiz CSY2010'* \u2014 revision",
        "• *'Upcoming deadlines'* \u2014 what\u2019s due soon",
        "• *'Help'* \u2014 full list of commands",
    ]
    return _r(
        f"I don\u2019t have a specific answer for that{name_bit} \U0001f914\n\n"
        f"Here are things I can help with right now:\n" + "\n".join(suggestions) + gpt_note,
        "unknown", mood=mood
    )


def _add_to_history(session: dict, role: str, content: str):
    """Add a message to GPT conversation history (truncated to 500 chars)."""
    if "history" not in session:
        session["history"] = []
    session["history"].append({"role": role, "content": content[:500]})
    if len(session["history"]) > 20:
        session["history"] = session["history"][-20:]


# ──────────────────────────────────────────────────────────
#  GPT-GENERATED QUIZ FROM UPLOADED DOCS
# ──────────────────────────────────────────────────────────
def _generate_quiz_from_docs(user, mod_id, code, mod_name, count=5, difficulty=None):
    """
    Attempt to generate MCQ quiz questions using GPT from the user's uploaded
    documents (or module description) when no seeded questions exist.
    Returns a list of dicts with keys: question, option_a/b/c/d, correct_answer, explanation
    or None if GPT is not available / no docs.
    """
    if not user:
        return None
    # Cap GPT quiz at 10 questions — 25 is too slow and risks JSON truncation
    count = min(count, 10)
    try:
        from config import get_api_key
        api_key = get_api_key()
        if not api_key:
            return None
        from openai import OpenAI
        # Gather doc content — only use docs linked to this specific module.
        # Do NOT fall back to all-user-docs: that causes questions from a different
        # module's brief to appear in this module's quiz (e.g. CSY2081 content in CSY2088 quiz).
        raw_pairs = get_all_document_texts(user["id"], mod_id)
        doc_text = ""
        for _fname, txt in (raw_pairs or []):
            if txt and txt.strip():
                doc_text += txt[:2000] + "\n\n"
                if len(doc_text) > 5000:
                    break
        if not doc_text:
            return None
        client = OpenAI(api_key=api_key)
        diff_label = difficulty or "Medium"
        diff_guidance = {
            "Easy":   "straightforward recall and definition questions suitable for first revision",
            "Medium": "conceptual and applied questions requiring some understanding",
            "Hard":   "challenging analytical and scenario-based questions requiring deep understanding, "
                      "common misconceptions as distractors, nuanced correct answers",
        }.get(diff_label, "conceptual questions")
        prompt = (
            f"You are a university lecturer creating a multiple-choice quiz for the module '{mod_name}'.\n"
            f"Difficulty level: **{diff_label}** — {diff_guidance}.\n"
            f"Using ONLY the content below, generate exactly {count} multiple-choice questions.\n"
            "Each question must have 4 options (A, B, C, D) with exactly one correct answer.\n"
            "Make questions varied — mix factual, conceptual, and applied questions.\n"
            "Respond with valid JSON — a JSON array of objects, each with these exact keys:\n"
            "  question_text, option_a, option_b, option_c, option_d, correct_answer (one of A/B/C/D), explanation\n"
            "Return ONLY the JSON array, no markdown, no commentary.\n\n"
            "DOCUMENT CONTENT:\n" + doc_text[:5000]
        )
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=4000,
        )
        import json as _json
        raw = resp.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip().rstrip("```").strip()
        questions = _json.loads(raw)
        result = []
        for q in questions[:count]:
            result.append({
                "question_text":  q.get("question_text", q.get("question", "")),
                "option_a":       q.get("option_a", ""),
                "option_b":       q.get("option_b", ""),
                "option_c":       q.get("option_c", ""),
                "option_d":       q.get("option_d", ""),
                "correct_answer": q.get("correct_answer", "A").strip().upper()[0],
                "explanation":    q.get("explanation", ""),
                "type":           "MCQ",
                "topic":          mod_name or "Document Quiz",
                "difficulty":     diff_label,
                "id":             None,
                "module_id":      mod_id,
            })
        return result if result else None
    except Exception:
        return None


# ──────────────────────────────────────────────────────────
#  MAIN RESPOND
# ──────────────────────────────────────────────────────────
def respond(user_text: str, session: dict, user=None, chat_session_id: str = None) -> dict:
    """
    user             = dict of logged-in user (or None for guest)
    session          = flask session sub-dict with quiz state + mood + history
    chat_session_id  = UUID for the current conversation (for persistent history)
    """
    result = _respond_inner(user_text, session, user)
    _persist(user, chat_session_id, user_text, result)
    return result


def _respond_inner(user_text: str, session: dict, user=None) -> dict:
    """Core respond logic — called by respond(), which handles persistence."""
    intent   = detect_intent(user_text)
    mood     = session.get("mood", "neutral")
    is_guest = user is None
    prefix   = _mood_prefix(mood) if mood != "neutral" else ""

    # short name helper
    fname = user["name"].split()[0].capitalize() if user else None

    # ── Active quiz ──────────────────────────────────────
    # Navigation intents that should always escape the quiz (student checks timetable mid-quiz etc.)
    _QUIZ_NAV_ESCAPE = re.compile(
        r'\b(timetable|schedule|monday|tuesday|wednesday|thursday|friday|'
        r'today.?s class|what.?s on|my class|my lecture|deadline|upcoming|'
        r'module info|stop|quit|exit|end\s+quiz|cancel|sign\s*out|log\s*out)\b',
        re.I
    )
    if session.get("quiz_active"):
        if re.search(r'\b(stop|quit|exit|end\s+quiz|cancel)\b', user_text, re.I):
            pass  # fall through to stop handler below
        elif _QUIZ_NAV_ESCAPE.search(user_text):
            pass  # fall through to normal intent routing — quiz stays active for next message
        else:
            return _handle_quiz_answer(user_text, session, user)

    # ── Stop quiz mid-way ────────────────────────────────
    if session.get("quiz_active") and re.search(r'\b(stop|quit|exit|end\s+quiz|cancel)\b', user_text, re.I):
        score = session.get("quiz_score", 0)
        total_done = session.get("quiz_index", 0)
        session["quiz_active"] = False
        # Clean up DB storage if logged-in
        if user and session.get("quiz_session_key"):
            try:
                clear_active_quiz(user["id"], session.pop("quiz_session_key"))
            except Exception:
                pass
        return _r(f"Quiz stopped. You got **{score}/{total_done}** so far. Come back anytime!", "chat", mood=mood)

    # ── Crisis / wellbeing follow-up ─────────────────────
    if session.get("_crisis_checkin") is not None:
        txt_lower = user_text.lower().strip()
        wants_talk    = bool(re.search(r'\btalk\b', txt_lower))
        wants_support = bool(re.search(r'\bsupport\b|student support|wellbeing|counsell', txt_lower))
        if wants_support:
            session.pop("_crisis_checkin", None)
            msg = ("📞 **Student Wellbeing Team** are the right people to talk to.\n\n"
                   "You can reach them:\n"
                   "• **Phone**: 01604 892807 (Mon–Fri, 9am–5pm)\n"
                   "• **Drop-in**: Avenue Campus, Park Hub\n"
                   "• **Online**: studentservices@northampton.ac.uk\n"
                   "• **Out of hours**: Samaritans 116 123 (24/7)\n\n"
                   "It takes courage to reach out — I'm proud of you for it. 💙")
            _add_to_history(session, "user", user_text)
            _add_to_history(session, "assistant", msg)
            return _r(msg, "support", mood="stressed")
        if wants_talk or session.get("_crisis_checkin") is True:
            # Keep in listening mode — pass to GPT with a compassionate system note
            session["_crisis_checkin"] = None
            session["_listening_mode"] = True
            session["mood"] = "stressed"
            # Route to GPT with context, it will respond empathetically
            return _gpt_respond(user_text, session, user, intent, "stressed")
        # Student typed a normal message (not talk/support) — clear the checkin state and continue
        session.pop("_crisis_checkin", None)

    # ── Listening mode (after crisis check-in, user chose 'talk') ──
    if session.get("_listening_mode"):
        # Detect if they seem to be moving on / mood improved
        if bool(re.search(r'\b(better|ok|okay|thanks|sorted|fine now|all good)\b', user_text.lower())):
            session.pop("_listening_mode", None)
            fname2 = f", {fname}" if fname else ""
            msg = (f"I'm really glad to hear that{fname2}. 💙 "
                   "Remember, Student Wellbeing (01604 892807) is always there if things feel heavy again. "
                   "Now — what can I help you with?")
            _add_to_history(session, "user", user_text)
            _add_to_history(session, "assistant", msg)
            return _r(msg, "support", mood="neutral")
        return _gpt_respond(user_text, session, user, intent, "stressed")

    # ── Bot identity ─────────────────────────────────────
    if intent == "bot_identity":
        return _r(
            "👋 I'm **Akosotto** — your AI study buddy for the University of Northampton!\n\n"
            "My name is inspired by the iconic character from the 1992 Malayalam film *Yodha* (Mohanlal) — "
            "the child Unnikuttan's famous call of **'Akosotto!'** 🎬\n\n"
            "I'm built by the CSY2088 team and powered by ChatGPT. I can help you with:\n"
            "• 📘 Module info & deadlines\n"
            "• 🕐 Timetables\n"
            "• 📝 Quiz & Game Mode\n"
            "• 💙 Mood support\n"
            "• ❓ Campus FAQs\n"
            "• 💬 Any question you throw at me!\n\n"
            "_What can I help you with today?_",
            "chat", mood=mood
        )

    # ── Current day ───────────────────────────────────────
    if intent == "current_day":
        now = datetime.now()
        day_name = now.strftime("%A")
        date_str = now.strftime("%B %d, %Y")
        return _r(
            f"📅 Today is **{day_name}, {date_str}**!\n\n"
            f"Want to check what classes are on today? Try *'timetable {day_name}'* 🕐",
            "chat", mood=mood
        )

    # ── Current time ──────────────────────────────────────
    if intent == "current_time":
        now = datetime.now()
        time_str = now.strftime("%H:%M")
        ampm_str = now.strftime("%I:%M %p").lstrip("0")
        date_str = now.strftime("%A, %B %d")
        return _r(
            f"⏰ It's **{time_str}** ({ampm_str}) on {date_str}.",
            "chat", mood=mood
        )

    # ── Mood updates ─────────────────────────────────────
    if intent == "mood_stressed":
        session["mood"] = "stressed"
        name_bit = f", {fname}" if fname else ""

        # ── Detect crisis-level language ──────────────────────
        crisis_keywords = r"\b(suicid|self.harm|hurt myself|end it|can't go on|no point|" \
                          r"give up on life|don't want to be here|hopeless|worthless|" \
                          r"not worth it|nobody cares|crisis)\b"
        is_crisis = bool(re.search(crisis_keywords, user_text.lower()))

        if is_crisis:
            msg = (f"💙 I hear you{name_bit}, and I'm genuinely glad you told me.\n\n"
                   "What you're feeling right now sounds really heavy. You don't have to carry this alone.\n\n"
                   "**Would you like to:**\n"
                   "• 💬 **Talk it through here** — I'll listen, no judgement\n"
                   "• 📞 **Connect with Student Support** — a real person who understands university life\n\n"
                   "Just reply **'talk'** or **'support'**, or tell me what's on your mind. "
                   "If this is an emergency, please call **999** or go to your nearest A&E.\n\n"
                   "🆘 **UON Student Wellbeing**: 01604 892807 (Mon–Fri 9–5)\n"
                   "🆘 **Samaritans** (24/7): 116 123\n"
                   "🆘 **Crisis Text Line**: Text SHOUT to 85258")
            session["_crisis_checkin"] = True
        else:
            msg = (f"💙 Hey{name_bit} — sounds like a tough moment, and that's completely valid.\n\n"
                   "**Would you like to talk through what's happening**, or would you prefer I help you "
                   "take something practical off your plate right now?\n\n"
                   "Just say **'talk'** and I'll listen — or pick one of these:\n"
                   "• 📅 **Check my deadlines** — see what's coming up\n"
                   "• 📝 **Quick quiz** — chip away at revision in 5 minutes\n"
                   "• 💡 **Motivate me** — a quick boost\n"
                   "• 📞 **Student Wellbeing** — 01604 892807 (Mon–Fri 9–5)")
            session["_crisis_checkin"] = False

        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", msg)
        return _r(msg, "support", mood="stressed")

    if intent == "mood_happy":
        session["mood"] = "happy"
        name_bit = f", {fname}" if fname else ""
        msg = (f"😊 That's wonderful to hear{name_bit}! When you're feeling this good, "
               "you're in the perfect state to get ahead of your work.\n\n"
               "**Let's make the most of this energy:**\n"
               "⚡ **Game Mode** — speed quiz to rack up XP (*'game mode'* then pick a module)\n"
               "🔥 **Hard Quiz** — push your limits (*'quiz CSY2030 hard'* or just *'hard quiz'*)\n"
               "📅 **Plan ahead** — check upcoming deadlines while you're on top (*'upcoming deadlines'*)\n"
               "🏆 **Leaderboard** — see how you rank against your peers\n\n"
               "*Happy energy is the best study fuel — go for it!* 🚀")
        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", msg)
        return _r(msg, "chat", mood="happy")

    if intent == "mood_sad":
        session["mood"] = "sad"
        name_bit = f"{fname}, " if fname else ""
        msg = (f"💙 {name_bit}I'm really glad you told me — it takes courage to say you're not okay.\n\n"
               "University can be genuinely hard sometimes, and feeling sad doesn't mean you're weak or failing — "
               "it means you're human.\n\n"
               "**I'm here with you. What would help most right now?**\n"
               "💬 **Talk it out** — just type what's on your mind, I'll listen\n"
               "☕ **Take a break** — sometimes stepping away is the wisest move\n"
               "🎵 **Study playlist** — ask me for a focus playlist suggestion\n"
               "💙 **Student Wellbeing** — 01604 892807 (Mon–Fri 9–5), real support from real people\n\n"
               "*You don't have to feel like this alone.* 🤍")
        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", msg)
        return _r(msg, "support", mood="sad")

    if intent == "mood_confused":
        session["mood"] = "confused"
        name_bit = f"{fname}! " if fname else ""
        msg = (f"🤔 No worries {name_bit}confusion just means you're on the edge of understanding something new.\n\n"
               "**Let's get you un-stuck — what kind of confused are we talking?**\n"
               "📚 **Module content** — *'tell me about [module code]'* and I'll break it down\n"
               "📝 **Assignment brief** — paste the question and I'll help you decode it\n"
               "🧪 **Quiz yourself** — sometimes testing is the fastest way to find the gaps\n"
               "🗓️ **What's due** — *'upcoming deadlines'* if you're not sure what to focus on\n"
               "📞 **Ask your tutor** — I can tell you who teaches any module\n\n"
               "*Every expert was once confused. Ask me anything — no question is too basic!* 💡")
        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", msg)
        return _r(msg, "chat", mood="confused")

    # ── Mood check ───────────────────────────────────────
    if intent == "mood_check":
        mood_labels = {
            "stressed":  "stressed 😤 — but I'm here to help!",
            "happy":     "happy 😊 — love that energy!",
            "sad":       "sad 💙 — and that's okay, you're not alone",
            "confused":  "confused 🤔 — let's clear that up!",
            "neutral":   "feeling neutral 😐 — a quiz could help!",
        }
        current = mood_labels.get(mood, "feeling okay 😐")
        return _r(f"📊 **Your current mood:** {current}\n\n"
                  f"You can update it anytime by selecting a mood below the chat input, "
                  f"or just tell me how you feel!", "chat", mood=mood)

    # ── Motivation ───────────────────────────────────────
    if intent == "motivation":
        quote = random.choice(MOTIVATIONAL_QUOTES.get(mood, MOTIVATIONAL_QUOTES["neutral"]))
        name_bit = f"Here you go, {fname}:\n\n" if fname else ""
        return _r(f"{name_bit}{quote}", "motivation", mood=mood)

    # ── Reminder set ─────────────────────────────────────
    if intent == "reminder_set":
        if is_guest:
            return _login_prompt("Deadline Reminders")
        return _r(
            f"🔔 **Reminders in Akosotto work automatically, {fname or 'there'}!**\n\n"
            "Every time you log in, the banner at the top shows all your **upcoming deadlines within 14 days** — no setup needed.\n\n"
            "To see them now, just refresh the page or check the 🔔 bar at the top.\n\n"
            "Want me to show your upcoming deadlines right now? Type *'upcoming deadlines'* 📅",
            "chat", mood=mood
        )

    # ── Greeting ─────────────────────────────────────────
    if intent == "greeting":
        time_greet = _get_time_greeting()
        if user:
            intro = f"Ayyo, **{fname}**! {time_greet} 👋 How's it going? What can I help you with today?"
        else:
            intro = f"Ayyo! {time_greet} 👋 I'm **Akosotto** — your AI study buddy for UON. Ask me anything! _(Tip: log in to unlock your personal timetable & deadlines)_"
        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", intro)
        return _r(intro, "greeting", mood=mood)

    # ── Personal Info ────────────────────────────────────
    if intent == "personal_info":
        if is_guest:
            return _r("👤 You're browsing as a **Guest** — I don't store any personal data about you (that's the whole point! 😊).\n\n"
                      "🔓 **Log in** to get a personalised experience where I know your name, course, year, and timetable!", "chat", mood=mood)

        # Build personalised profile card
        course_name = user.get("course_name") or "Not set"
        year_labels = {1:"1st Year",2:"2nd Year",3:"3rd Year",4:"4th Year"}
        raw_year = user.get("year_of_study") or user.get("year")
        year = year_labels.get(raw_year, f"Year {raw_year or '?'}")
        tt_status = "✅ Uploaded" if has_timetable(user["id"]) else "❌ Not uploaded yet"

        msg = (f"🎓 **Your UON Buddy Profile**\n\n"
               f"**👤 Name:** {user['name']}\n"
               f"**🆔 Student ID:** {user['student_id']}\n"
               f"**📧 Email:** {user.get('email') or 'Not set'}\n"
               f"**📚 Course:** {course_name}\n"
               f"**📅 Year:** {year}\n"
               f"**🗓️ Timetable:** {tt_status}\n\n"
               f"_Your data is stored securely and never shared. You can delete your account anytime._")
        return _r(msg, "profile", mood=mood)

    # ── Help ─────────────────────────────────────────────
    if intent == "help":
        name_bit = f", {fname}" if fname else ""
        lines = (f"**📚 Here's what I can do{name_bit}:**\n\n"
                 "**Always available (Guest + Login):**\n"
                 "• Module info: *CSY2088*, *tell me about machine learning*\n"
                 "• Deadlines: *deadline CSY2088*\n"
                 "• General timetable: *timetable Monday*\n"
                 "• Quiz (no history): *quiz* → I'll ask which module, or *quiz CSY2088 hard*\n"
                 "• FAQs: library, Wi-Fi, NILE, late policy, GenAI policy…\n"
                 "• Mood support: *I'm stressed*, *I feel great*, *I'm bored*\n"
                 "• Motivation: *motivate me*, *encourage me*\n"
                 "• **Open chat**: ask me anything — powered by ChatGPT!\n\n"
                 "**🔒 Login only:**\n"
                 "• **My profile** — *what's my name / my course*\n"
                 "• Personal timetable (upload your .ics from NILE)\n"
                 "• Deadline reminders\n"
                 "• Quiz history & progress\n"
                 "• Personalised course-aware answers\n\n"
                 "**Tip:** Click any chip above for quick access!")
        return _r(lines, "help", mood=mood)

    # ── Who teaches my course? ───────────────────────────
    if re.search(r'\b(who teaches|who.s my (lecturer|tutor|prof)|my (lecturer|tutor|staff)|staff for my course|who are (my|the) (lecturers?|tutors?|staff))\b', user_text, re.I):
        if user:
            try:
                course_code = user.get("course_code","") or ""
                course_name = ""
                if not course_code:
                    from database import get_conn
                    with get_conn() as _c:
                        _row = _c.execute(
                            "SELECT c.code, c.name FROM courses c JOIN users u ON u.course_id=c.id WHERE u.id=?",
                            (user["id"],)
                        ).fetchone()
                        if _row:
                            course_code = _row["code"]
                            course_name = _row["name"]
                if course_code:
                    staff_list = get_staff_for_course(course_code)
                    if staff_list:
                        display_name = course_name if course_name else course_code
                        lines = [f"👩‍🏫 **Staff for {display_name}:**\n"]
                        for s in staff_list:
                            entry = f"• **{s['name']}** — {s['title']}"
                            # Email addresses are not shown — staff directory data may be inaccurate
                            lines.append(entry)
                        msg = "\n".join(lines)
                    else:
                        msg = f"No staff listed for your course ({course_code}) yet — this data is being updated regularly."
                else:
                    msg = "I couldn't find your course. Make sure your profile has a course set."
            except Exception as e:
                msg = "Couldn't fetch staff info right now. Try asking me anything else!"
        else:
            msg = "Log in to see staff for your course — I'll match them to your enrolled programme."
        return _r(prefix + msg, "module_info", mood=mood)

    # ── Module info ──────────────────────────────────────
    code = extract_module_code(user_text)
    # If the query contains a deadline keyword alongside a module code, treat it as deadline — not module_info
    _has_deadline_kw = bool(re.search(r'\b(deadline|due|submit|hand.?in|when is|submission)\b', user_text, re.I))
    if code and _has_deadline_kw:
        intent = "deadline"
    if code and intent not in ("deadline","timetable_day","quiz_start","game_mode"):
        mod = get_module_by_code(code)
        if mod:
            _lname  = mod.get('leader_name') or ''
            _lemail = mod.get('leader_email') or ''
            # Sanitise "None" strings stored from old data
            if _lname  == 'None': _lname  = ''
            if _lemail == 'None': _lemail = ''
            # Fallback 1: check user's timetable entries for this module code
            if not _lname and user:
                for _ev in get_user_timetable(user["id"]):
                    _ev_dict = dict(_ev) if not isinstance(_ev, dict) else _ev
                    _ev_lec  = (_ev_dict.get('lecturer') or '').strip()
                    if _ev_lec and re.search(r'\b' + re.escape(code) + r'\b',
                                             (_ev_dict.get('summary') or ''), re.I):
                        _lname = _ev_lec
                        break
            # Fallback 2: check extracted deadlines from uploaded docs
            if not _lname and user:
                _ext = get_user_extracted_deadlines(user["id"], code)
                for _x in _ext:
                    _xl = (_x.get('leader_name') or '').strip()
                    if _xl and _xl != 'None':
                        _lname  = _xl
                        _lemail = (_x.get('leader_email') or '').strip() or _lemail
                        break
            if _lname:  # never expose email — it may be guessed/inaccurate
                leader_str = f"**Module Leader:** {_lname}\n\n"
            else:
                leader_str = "**Module Leader:** Not yet assigned\n\n"
            _desc = mod.get('description') or "No description available."
            msg = (f"📘 **{mod['code']} — {mod['name']}**\n\n"
                   f"**Level:** {mod['level']}  |  **Credits:** {mod['credits']}  |  **Semester:** {mod['semester']}\n\n"
                   f"{_desc}\n\n"
                   f"{leader_str}"
                   f"_Ask me about **deadlines**, **timetable**, or **quiz** for {code}!_")
        else:
            results = search_modules(code)
            msg = ("Found:\n" + "\n".join(f"• **{r['code']}** — {r['name']}" for r in results)) if results else f"Module **{code}** not found. Try codes like CSY2088."
        _add_to_history(session, "user", user_text)
        _add_to_history(session, "assistant", msg)
        return _r(prefix + msg, "module_info", mood=mood)

    if intent == "module_info" and not code:
        kw = re.sub(r'\b(tell me about|who teaches|module info|module details|lecturer|leader)\b', '', user_text, flags=re.I).strip()
        results = search_modules(kw) if len(kw) > 2 else []
        if results:
            r = results[0]
            msg = (f"📘 **{r['code']} — {r['name']}**\n\n{r['description']}\n\n"
                   f"**Leader:** {r['leader_name'] or 'Not yet assigned'}")
            return _r(prefix + msg, "module_info", mood=mood)
        else:
            # No module found — route to GPT for general questions
            return _gpt_respond(user_text, session, user, "unknown", mood)

    # ── Deadlines ────────────────────────────────────────
    if intent == "deadline":
        code = extract_module_code(user_text)
        if code and user:
            # Show only deadlines extracted from the student's own uploaded briefs
            _ext_dl = [x for x in get_user_extracted_deadlines(user["id"], code)
                       if x.get("title") and (x.get("due_date") or x.get("description"))]
            if _ext_dl:
                mod = get_module_by_code(code)
                _mname = f" — {mod['name']}" if mod else ""
                msg = f"📅 **{code.upper()}{_mname} Deadlines (from your uploaded briefs):**\n\n"
                for _x in _ext_dl:
                    _due = f"  Due: `{_x['due_date']}`" if _x.get('due_date') else ""
                    _desc = f"  — {_x['description']}" if _x.get('description') else ""
                    _src  = f" _(from {_x['filename']})_" if _x.get('filename') else ""
                    msg += f"• **{_x['title']}**{_due}{_desc}{_src}\n"
                if mood == "stressed":
                    msg += "\n\n💙 _Feeling overwhelmed? Break it into daily tasks — even 30 mins a day adds up!_"
            else:
                msg = (f"No deadlines found for **{code.upper()}** in your uploaded documents yet.\n"
                       f"Upload your assessment brief for **{code.upper()}** and I'll pull the deadlines straight from it! 📎")
        elif not user:
            msg = "Please log in to view your personal deadlines from uploaded assessment briefs."
        else:
            # No module code — show all extracted deadlines for the user
            _ext_dl = [x for x in get_user_extracted_deadlines(user["id"])
                       if x.get("title") and x.get("due_date")]
            if _ext_dl:
                lines = ["📅 **Your Deadlines (from uploaded assessment briefs):**\n"]
                for _x in _ext_dl:
                    _src = f" _{_x['filename']}_" if _x.get('filename') else ""
                    lines.append(f"• `{_x['due_date']}` — **{_x.get('module_code') or '?'}**: {_x['title']}{_src}")
                msg = "\n".join(lines)
            else:
                msg = ("No deadlines found in your uploaded documents yet.\n"
                       "Upload your assessment briefs and I'll automatically extract all your deadlines! 📎")
        return _r(prefix + msg, "deadline", mood=mood)

    if intent == "upcoming_deadlines":
        if user:
            from datetime import date as _date, timedelta as _td
            _today = _date.today().isoformat()
            _cutoff = (_date.today() + _td(days=30)).isoformat()
            _ext_dl = [x for x in get_user_extracted_deadlines(user["id"])
                       if x.get("title") and x.get("due_date")
                       and x["due_date"] >= _today and x["due_date"] <= _cutoff]
            if _ext_dl:
                lines = ["📅 **Deadlines in the next 30 days (from your uploaded briefs):**\n"]
                for _x in _ext_dl:
                    _src = f" _{_x['filename']}_" if _x.get('filename') else ""
                    lines.append(f"• `{_x['due_date']}` — **{_x.get('module_code') or '?'}**: {_x['title']}{_src}")
                msg = "\n".join(lines)
            else:
                msg = "No upcoming deadlines in the next 30 days from your uploaded assessment briefs — enjoy! 🎉"
        else:
            msg = "Please log in to view your upcoming deadlines."
        return _r(prefix + msg, "deadline", mood=mood)

    # ── Timetable ────────────────────────────────────────
    if intent == "timetable_day":
        code = extract_module_code(user_text)
        day  = extract_day(user_text)

        # Personal timetable (login only)
        if user and has_timetable(user["id"]):
            def _fmt_slot(s):
                """Format a timetable slot, appending lecturer if known."""
                # Convert sqlite3.Row to dict if needed (sqlite3.Row has no .get())
                if not isinstance(s, dict):
                    s = dict(s)
                line = f"• {s['start_time']}–{s['end_time']} — **{s['summary']}**  📍{s['location']}"
                # Prefer the canonical name from module_leaders (properly cased) over
                # whatever was stored in user_timetable (may be all-caps from MyTimetable)
                lec = ""
                # Try to resolve from module code in the summary
                _code_m = re.search(r'\b([A-Z]{2,5}\d{3,4})\b', s.get("summary",""), re.I)
                if _code_m:
                    _mod_ldr = get_module_leader_name(_code_m.group(1).upper())
                    if _mod_ldr:
                        lec = _mod_ldr
                if not lec:
                    # Fall back to stored lecturer, normalised to title-case
                    lec = (s.get("lecturer") or "").strip()
                    if lec:
                        lec = " ".join(p.title() for p in lec.split())
                if lec:
                    line += f"  👤 {lec}"
                return line

            # Detect active semester from the query or fall back to DB semester label
            _sem = None
            if re.search(r'\bsem(ester)?\s*1\b|semester\s*one\b', user_text, re.I):
                _sem = "S1"
            elif re.search(r'\bsem(ester)?\s*2\b|semester\s*two\b', user_text, re.I):
                _sem = "S2"
            else:
                # Check which semester tags are present in DB
                from database import get_conn as _gc, get_semester_label as _gsl
                with _gc() as _c:
                    _sems = _c.execute(
                        "SELECT DISTINCT semester FROM user_timetable WHERE user_id=? AND semester IN ('S1','S2')",
                        (user["id"],)
                    ).fetchall()
                _sem_vals = [r["semester"] for r in _sems]
                if len(_sem_vals) == 1:
                    _sem = _sem_vals[0]  # only one semester uploaded — use it
                elif len(_sem_vals) > 1:
                    # Both S1 and S2 present — pick the calendar-active one
                    _active_label = _gsl()
                    if _active_label.endswith("S2"):
                        _sem = "S2"
                    elif _active_label.endswith("S1"):
                        _sem = "S1"
                # else: only 'current' rows exist — _sem stays None, show all

            if day:
                slots = get_user_timetable(user["id"], day, semester=_sem)
                if slots:
                    sem_label = f" (Sem {_sem[1]})" if _sem else ""
                    lines = [f"🕐 **{fname}'s {day} Timetable{sem_label}:**\n" if fname else f"🕐 **Your {day} Timetable{sem_label}:**\n"]
                    for s in slots:
                        lines.append(_fmt_slot(s))
                    return _r(prefix + "\n".join(lines), "timetable", mood=mood)
            else:
                slots = get_user_timetable(user["id"], semester=_sem)
                if slots:
                    by_day = {}
                    for s in slots:
                        by_day.setdefault(s["day"],[]).append(s)
                    sem_label = f" — Semester {_sem[1]}" if _sem else ""
                    lines = [f"🕐 **{fname}'s Weekly Timetable{sem_label}:**\n" if fname else f"🕐 **Your Weekly Timetable{sem_label}:**\n"]
                    for d in ["Monday","Tuesday","Wednesday","Thursday","Friday"]:
                        if d in by_day:
                            lines.append(f"\n**{d}**")
                            for s in by_day[d]:
                                lines.append(f"  {_fmt_slot(s)}")
                    return _r(prefix + "\n".join(lines), "timetable", mood=mood)

        # Module-specific timetable
        if code:
            mod = get_module_by_code(code)
            if mod:
                slots = get_timetable_for_module(mod["id"])
                lines = [f"🕐 **{mod['code']} Timetable:**\n"] if slots else []
                for s in slots:
                    lines.append(f"• **{s['day']}** {s['start_time']}–{s['end_time']} — {s['session_type']} in {s['room']}")
                msg = "\n".join(lines) if lines else f"No timetable for **{code}** in the database."
            else:
                msg = f"Module **{code}** not found."
            return _r(prefix + msg, "timetable", mood=mood)

        # Day-based general timetable
        if day:
            slots = get_timetable_for_day(day)
            if slots:
                lines = [f"🕐 **{day} — General Timetable:**\n"]
                for s in slots:
                    lines.append(f"• {s['start_time']}–{s['end_time']} — **{s['code']}** {s['session_type']} | {s['room']}")
                lines.append("\n_💡 Log in and upload your .ics for your personal timetable._" if is_guest else "")
                msg = "\n".join(lines)
            else:
                msg = f"No sessions for **{day}** in the database."
            return _r(prefix + msg, "timetable", mood=mood)

        # Prompt
        if is_guest:
            msg = ("Which day? (e.g. *timetable Monday*)\n\n"
                   "🔒 **Log in & upload your .ics** from NILE for your personal timetable.")
        elif not has_timetable(user["id"]):
            msg = ("Which day? (e.g. *timetable Monday*)\n\n"
                   f"📥 **{fname}, you haven't uploaded your timetable yet.** Click **Upload Timetable** in the top bar!")
        else:
            msg = f"Which day would you like, {fname}? (e.g. *timetable Monday* or *timetable CSY2088*)"
        return _r(msg, "timetable", mood=mood)

    # ── Quiz / Game ──────────────────────────────────────
    if intent in ("quiz_start","game_mode"):
        code       = extract_module_code(user_text)
        # Partial code fallback: "quiz 2088" → "CSY2088" by matching 4-digit suffix
        # against user's personal modules
        if not code and user and not is_guest:
            _num = re.search(r'\b(\d{4})\b', user_text)
            if _num:
                _suffix = _num.group(1)
                try:
                    _pmods = get_personal_modules(user["id"])
                    for _m in _pmods:
                        if _m["code"].endswith(_suffix):
                            code = _m["code"]
                            break
                except Exception:
                    pass
        difficulty = extract_difficulty(user_text)
        # Inherit pending difficulty from a previous "which module?" prompt
        if not difficulty and session.get("pending_quiz_difficulty"):
            difficulty = session.pop("pending_quiz_difficulty")
        else:
            session.pop("pending_quiz_difficulty", None)
        # Inherit intent (game vs quiz) from pending prompt if not already game_mode
        if intent != "game_mode" and session.get("pending_quiz_intent") == "game_mode":
            intent = "game_mode"
        session.pop("pending_quiz_intent", None)
        count      = 20 if intent == "game_mode" else 25   # SD: 20 Qs max = longer survival potential
        mod_id = None; mod_name = "General"

        # If no module code was given, prompt the user to specify one
        if not code:
            label = "⚡ Sudden Death" if intent == "game_mode" else "📝 Quiz"
            hint_chips = ""
            if user and not is_guest:
                try:
                    personal = get_personal_modules(user["id"])
                    if personal:
                        cmd_prefix = "game mode" if intent == "game_mode" else "quiz"
                        chip_strs  = "  ".join([f"*{cmd_prefix} {m['code']}*" for m in personal[:6]])
                        hint_chips = f"\n\n📚 **Your modules:** {chip_strs}"
                except Exception:
                    pass
            cmd = "game mode" if intent == "game_mode" else "quiz"
            diff_suffix = f" {difficulty.lower()}" if difficulty else ""
            session["pending_quiz_difficulty"] = difficulty
            session["pending_quiz_intent"]     = intent
            if not hint_chips:
                hint_chips = f"\n\nExample: *{cmd} CSY2088{diff_suffix}*"
            teaser = (
                " One wrong answer ends it — how far can you go?"
                if intent == "game_mode" else ""
            )
            return _r(
                f"Which module for {label}?{teaser}\n\n"
                f"Just type the module code (e.g. *{cmd} CSY2088{diff_suffix}*){hint_chips}",
                "chat", mood=mood
            )

        if code:
            mod = get_module_by_code(code)
            if mod: mod_id = mod["id"]; mod_name = f"{mod['code']} — {mod['name']}"

        qs = get_quiz_questions(mod_id, difficulty, count)
        if not qs and difficulty:
            # No questions at the requested difficulty — try any difficulty as fallback
            qs = get_quiz_questions(mod_id, None, count)
        if not qs:
            # Try to generate quiz from uploaded documents using GPT
            generated = _generate_quiz_from_docs(user, mod_id, code, mod_name, count, difficulty=difficulty)
            if generated:
                qs = generated
            else:
                # Friendly message listing what modules DO have questions
                with_q = []
                try:
                    with get_conn() as _c:
                        rows = _c.execute(
                            "SELECT DISTINCT m.code FROM quiz_questions qq JOIN modules m ON qq.module_id=m.id LIMIT 6"
                        ).fetchall()
                        with_q = [r["code"] for r in rows]
                except Exception:
                    with_q = ["CSY2088", "CSY2030", "CSY2010", "CSY1018", "CSY3030"]
                hint = (", ".join(with_q) if with_q else "CSY2088, CSY2030")
                mod_label = code or "that module"
                docs_hint = ""
                if user:
                    try:
                        ud = get_all_document_texts(user["id"], mod_id)
                        if ud:
                            docs_hint = "\n\n📎 _I can see you've uploaded documents for this module. Add an OpenAI key in Settings and I'll generate quiz questions from them!_"
                    except Exception:
                        pass
                return _r(
                    f"📝 No pre-loaded quiz questions for **{mod_label}** yet.\n\n"
                    f"Modules with questions ready: {hint}\n"
                    f"Or try uploading lecture notes and adding an OpenAI key — I'll quiz you from your own content!{docs_hint}",
                    "chat", mood=mood
                )

        qs_dicts = [dict(q) for q in qs]
        # For Sudden Death: sort questions Easy → Medium → Hard so difficulty
        # escalates naturally with the player's streak / multiplier level
        if intent == "game_mode":
            _diff_order = {"easy": 0, "medium": 1, "hard": 2}
            qs_dicts.sort(key=lambda x: _diff_order.get((x.get("difficulty") or "medium").lower(), 1))

        if user:
            # Logged-in: save questions to DB, keep only small metadata in session cookie
            quiz_key = _secrets.token_hex(8)
            save_active_quiz(user["id"], quiz_key, qs_dicts)
            session.update({
                "quiz_active":      True,
                "quiz_session_key": quiz_key,
                "quiz_total":       len(qs),
                "quiz_index":       0,
                "quiz_score":       0,
                "quiz_module":      mod_name,
                "quiz_module_id":   mod_id,
                "quiz_difficulty":  difficulty,
                "game_mode":        intent == "game_mode",
            })
        else:
            # Guest: store questions in session (limited to 10 for game mode)
            session.update({
                "quiz_active":    True,
                "quiz_questions": qs_dicts,
                "quiz_index":     0,
                "quiz_score":     0,
                "quiz_module":    mod_name,
                "quiz_module_id": mod_id,
                "quiz_difficulty": difficulty,
                "game_mode":      intent == "game_mode",
            })

        # ── Sudden Death extra session state ─────────────────
        if intent == "game_mode":
            session["game_streak"]          = 0
            session["game_xp_earned"]       = 0
            session["game_question_sent_at"] = time.time()

        if is_guest:
            note = "\n_ℹ️ Log in to save your streak record and earn XP._"
        else:
            note = f"\n_Streaks are saved to your profile, {fname}. Beat your record!_"

        if intent == "game_mode":
            # ── SUDDEN DEATH start message ────────────────────
            mult_table = (
                "• **3** correct → 🔥 **2×** XP\n"
                "• **6** correct → 💥 **3×** XP\n"
                "• **10** correct → 🌟 **5×** XP\n"
                "• **15** correct → 👑 **10×** GOAT MODE"
            )
            hype_sd = {
                "stressed": "\n\n💙 Breathe. One question at a time.",
                "happy":    "\n\n⚡ You're fired up — perfect time to go deep.",
                "sad":      "\n\n💙 Channel it. Prove something to yourself.",
                "confused": "\n\n🧩 Use this to find your gaps — no shame in dying early.",
                "neutral":  "",
            }.get(mood, "")
            msg = (
                f"⚡ **SUDDEN DEATH — {mod_name}**\n\n"
                f"**One wrong answer and it's GAME OVER.** No mercy. No retries.\n\n"
                f"Stay alive longer = unlock XP multipliers:\n{mult_table}\n\n"
                f"⏱️ **Timer:** 30s per question — shrinks to 10s as you go deeper.\n"
                f"📈 **Difficulty:** Questions get harder as your streak climbs.\n\n"
                f"Up to **{len(qs)}** questions. How far can you go?{hype_sd}{note}\n"
            )
        else:
            # ── Normal quiz start message ─────────────────────
            diff_label = f" · {difficulty}" if difficulty else ""
            hype = {
                "stressed":  " You've got this — one question at a time! 💙",
                "happy":     " You're in the zone — let's go! ⚡",
                "sad":       " A quick quiz might help clear your head 💙",
                "confused":  " This is a great way to fill in the gaps! 🧩",
                "neutral":   ""
            }.get(mood, "")
            msg = (f"📝 **Quiz Mode — {mod_name}{diff_label}**{hype}\n\n"
                   f"{len(qs)} questions. Answer A/B/C/D below. Type **stop** to quit.{note}\n")

        _first_time_limit = _sd_time_limit(0) if intent == "game_mode" else 0
        return {
            "message": msg, "type": "quiz_start",
            "quiz_data": _fmt_q(qs_dicts[0], 1, len(qs_dicts), time_limit=_first_time_limit),
            "mood": mood
        }

    # ── Quiz history (login only) ─────────────────────────
    if intent == "quiz_history":
        if is_guest: return _login_prompt("Quiz History")
        from database import get_quiz_history
        hist = get_quiz_history(user["id"])
        if not hist:
            return _r(f"You haven't completed any quizzes yet, {fname}! Try *'quiz CSY2088'* to get started 🎯", "chat", mood=mood)
        lines = [f"📊 **{fname}'s Quiz History:**\n"]
        for h in hist:
            bar = "█" * (h["pct"]//10) + "░" * (10-h["pct"]//10)
            lines.append(f"• **{h['code']}** — {h['score']}/{h['total']} ({h['pct']}%)  `{bar}`  _{h['timestamp'][:10]}_")
        best = max(hist, key=lambda x: x["pct"])
        lines.append(f"\n🏆 **Best score:** {best['code']} — {best['pct']}%")
        return _r("\n".join(lines), "quiz_history", mood=mood)

    # ── FAQ handlers ─────────────────────────────────────
    faq_kw = {
        "faq_library":"library","faq_wifi":"wifi","faq_print":"print",
        "faq_student_hub":"student hub","faq_wellbeing":"wellbeing","faq_it":"nile",
        "faq_late":"late","faq_submit":"submit","faq_genai":"genai",
        "faq_careers":"career","faq_sport":"sport",
    }
    if intent in faq_kw:
        faqs = get_faqs_by_keyword(faq_kw[intent])
        if faqs:
            f = faqs[0]
            msg = f"**{f['question']}**\n\n{f['answer']}"
            if len(faqs)>1: msg += f"\n\n_I have {len(faqs)-1} more related answers — just ask!_"
        else:
            svs = get_service(faq_kw[intent])
            if svs:
                s = svs[0]
                msg = f"🏛️ **{s['name']}**\n{s['description']}\n\n📍 {s['location']} | 🕐 {s['hours']} | 📞 {s['contact']}"
            else:
                msg = "I couldn't find that info. Try the UON Student Hub or northampton.ac.uk."
        return _r(prefix + msg, "faq", mood=mood)

    # ── My Grades (personal grade tracker) ───────────────
    if intent == "my_grades":
        if not user:
            return _login_prompt("Grade Tracker")
        try:
            summary = get_grade_summary(user["id"])
        except Exception:
            summary = None

        if not summary or not summary.get("modules"):
            return _r(
                "📊 **Your Grade Tracker is empty.**\n\n"
                "You haven't added any grades yet. Use the **📊 Grades** button in the top nav (or ask me to help) "
                "to track your marks, and I'll calculate your weighted average and predicted degree classification.\n\n"
                "💡 *Tip: You can type something like **'add grade CSY2088 coursework 72 50%'** to add a mark.*",
                "my_grades", mood=mood
            )

        lines = ["**📊 Your Grade Tracker**\n"]
        for code, data in summary["modules"].items():
            avg = data["weighted_avg"]
            cls_emoji = "🏆" if avg >= 70 else "✅" if avg >= 60 else "🟡" if avg >= 50 else "⚠️" if avg >= 40 else "❌"
            lines.append(f"**{code}** — {cls_emoji} {avg}% ({data['count']} assessment{'s' if data['count']!=1 else ''})")
            for e in data["entries"]:
                lines.append(f"  • {e['assessment']}: {e['mark']}% (weight {e['weight']}%)")

        overall = summary.get("overall")
        cls = summary.get("classification") or ""
        if overall is not None:
            cls_emoji = "🏆" if overall >= 70 else "✅" if overall >= 60 else "🟡" if overall >= 50 else "⚠️" if overall >= 40 else "❌"
            lines.append(f"\n**Overall Average:** {cls_emoji} **{overall}%**")
            lines.append(f"**Predicted Classification:** {cls}")

        lines.append("\n_Use the **📊 Grades** button to add or remove entries._")
        return _r("\n".join(lines), "my_grades", mood=mood)

    # ── Grade info ───────────────────────────────────────
    if intent == "grade_info":
        return _r("**📊 UON Grade Boundaries:**\n\n"
                  "• **First Class:** 70%+\n"
                  "• **Upper Second (2:1):** 60–69%\n"
                  "• **Lower Second (2:2):** 50–59%\n"
                  "• **Third:** 40–49%\n"
                  "• **Fail:** below 40%\n\n"
                  "**Pass mark:** 40% (UG) | 50% (PG)\n"
                  "**Late ≤7 days:** capped at 40%\n"
                  "**Late >7 days:** 0%", "faq", mood=mood)

    # ── Study Suggestion (personalised "what should I study?") ──
    if intent == "study_suggest":
        if not user:
            return _login_prompt("Study Suggestions")

        # Gather all data for the plan
        _qhist   = {}
        _grades  = {}
        _deadlines = []
        _personal_mods = []
        try: _qhist = get_quiz_history_by_module(user["id"]) or {}
        except Exception: pass
        try:
            _gsummary = get_grade_summary(user["id"])
            _grades   = _gsummary.get("modules", {})
        except Exception: pass
        try:
            from datetime import date as _dsd, timedelta as _tdsd
            _today_sd = _dsd.today().isoformat()
            _cut_sd = (_dsd.today() + _tdsd(days=30)).isoformat()
            _deadlines = [x for x in get_user_extracted_deadlines(user["id"])
                          if x.get("due_date") and x["due_date"] >= _today_sd and x["due_date"] <= _cut_sd]
        except Exception: _deadlines = []
        try: _personal_mods = get_personal_modules(user["id"])
        except Exception: pass

        # Build a data snapshot for GPT
        _data_lines = []

        # Grades
        if _grades:
            _data_lines.append("GRADE DATA:")
            for code, gdata in _grades.items():
                _data_lines.append(f"  {code}: weighted avg = {gdata.get('weighted_avg','?')}% "
                                   f"({gdata.get('count','?')} entries)")
        else:
            _data_lines.append("GRADE DATA: none recorded yet")

        # Quiz history
        if _qhist:
            _data_lines.append("QUIZ HISTORY (per module, chronological):")
            for code, attempts in _qhist.items():
                scores = [a["pct"] for a in attempts]
                avg    = round(sum(scores)/len(scores), 1)
                trend  = ""
                if len(scores) >= 2:
                    d = scores[-1] - scores[-2]
                    trend = f", trend: {'+'+str(d) if d>=0 else str(d)}% last attempt"
                _data_lines.append(f"  {code}: scores={scores}, avg={avg}%{trend}")
        else:
            _data_lines.append("QUIZ HISTORY: none yet")

        # Upcoming deadlines
        if _deadlines:
            _data_lines.append("UPCOMING DEADLINES (next 30 days, from uploaded briefs):")
            for d in _deadlines[:5]:
                _mod = d.get("module_code") or d.get("code") or "?"
                _data_lines.append(f"  {_mod}: {d['title']} due {d['due_date']}")

        # Enrolled modules
        if _personal_mods:
            _data_lines.append("MODULES ENROLLED:")
            for m in _personal_mods:
                _data_lines.append(f"  {m['code']} — {m['name']}")

        _data_snapshot = "\n".join(_data_lines)

        # Attempt GPT-powered plan
        try:
            from config import get_api_key, get_model
            _api_key = get_api_key()
            if _api_key:
                from openai import OpenAI as _OAI
                _client = _OAI(api_key=_api_key)
                _prompt = (
                    f"You are Akosotto, an AI study buddy for a University of Northampton student named {fname}.\n\n"
                    f"Based on the following data, write a detailed, personalised study plan.\n\n"
                    f"{_data_snapshot}\n\n"
                    "Your plan MUST:\n"
                    "1. Reference the student's ACTUAL scores and grades by module code\n"
                    "2. Prioritise urgent deadlines first (by date)\n"
                    "3. Identify specific weak areas based on quiz scores (<60% = weak, 60-75% = developing)\n"
                    "4. Give a concrete weekly study schedule (Mon–Sun, how many hours per module)\n"
                    "5. Suggest specific Akosotto actions: e.g. `quiz CSY2088 hard`, `quiz CSY2030 easy`\n"
                    "6. Explain WHY each recommendation is made (reference their actual numbers)\n"
                    "7. Keep a motivating, supportive tone\n"
                    "8. Be concise but specific — 300-400 words max\n"
                    "Format using markdown with bold headers. Do NOT give generic advice.\n"
                )
                _resp = _client.chat.completions.create(
                    model=get_model(),
                    messages=[{"role": "user", "content": _prompt}],
                    max_tokens=600,
                    temperature=0.5,
                )
                _plan = _resp.choices[0].message.content.strip()
                return _r(f"{_mood_prefix(mood)}{_plan}", "study_suggest", mood=mood)
        except Exception:
            pass

        # Fallback: rule-based plan (if no API key or GPT failed)
        lines = [f"{_mood_prefix(mood)}**📚 Your Personalised Study Plan**\n"]
        suggestions = []

        # 1. Modules with upcoming deadlines → urgent priority
        if _deadlines:
            lines.append("**⏰ Urgent — upcoming deadlines:**")
            for d in _deadlines[:3]:
                lines.append(f"  • **{d['code']}** — {d['title']} due `{d['due_date']}` ({d['weight_pct']}% weight)")
                suggestions.append(d['code'])

        # 2. Quiz history — flag weak modules
        if _qhist:
            weak = [(code, round(sum(a["pct"] for a in attempts)/len(attempts), 1))
                    for code, attempts in _qhist.items()
                    if round(sum(a["pct"] for a in attempts)/len(attempts), 1) < 65]
            weak.sort(key=lambda x: x[1])
            if weak:
                lines.append("\n**📉 Weak areas (quiz avg < 65%):**")
                for code, avg in weak[:3]:
                    attempts = _qhist[code]
                    delta_str = ""
                    if len(attempts) >= 2:
                        d = attempts[-1]["pct"] - attempts[-2]["pct"]
                        delta_str = f" ({'📈' if d > 0 else '📉'} {'+' if d >= 0 else ''}{d}% last attempt)"
                    lines.append(f"  • **{code}** — avg **{avg}%**{delta_str}  →  `quiz {code} easy` to rebuild confidence")
                    if code not in suggestions: suggestions.append(code)

        # 3. Grade data
        if _grades:
            low = [(c, gdata["weighted_avg"]) for c, gdata in _grades.items() if gdata["weighted_avg"] < 55]
            low.sort(key=lambda x: x[1])
            if low:
                lines.append("\n**📊 Grade risk (weighted avg < 55%):**")
                for code, avg in low[:3]:
                    lines.append(f"  • **{code}** — current avg **{avg}%** — needs ≥40% to pass  →  prioritise revision")

        # 4. Unquizzed modules
        quizzed = set(_qhist.keys())
        unquizzed = [m["code"] for m in _personal_mods if m["code"] not in quizzed]
        if unquizzed:
            lines.append("\n**🆕 Untested modules:**")
            for code in unquizzed[:3]:
                lines.append(f"  • **{code}** — no quiz data  →  `quiz {code} easy` to baseline yourself")

        if len(lines) == 1:
            lines.append("No data yet — take a quiz or log your grades and I'll build you a real plan!")
        else:
            if suggestions:
                lines.append(f"\n💡 **Start here:** `quiz {suggestions[0]}`")
            lines.append("\n_Add an OpenAI key in Admin → Settings for a GPT-powered, detailed study plan._")

        return _r("\n".join(l for l in lines if l is not None), "study_suggest", mood=mood)

    # ── Quiz Improvement Path ─────────────────────────────
    if intent == "quiz_improve":
        if not user:
            return _login_prompt("Quiz Improvement Path")
        try:
            qhist = get_quiz_history_by_module(user["id"])
        except Exception:
            qhist = {}

        if not qhist:
            return _r(
                "**📈 Quiz Improvement Path**\n\n"
                "You haven't taken any quizzes yet!\n\n"
                "Try: `quiz CSY2088` — I'll track your scores over time and show you how you're improving. "
                "After a few attempts per module, I'll show trends and suggest what to focus on.",
                "quiz_improve", mood=mood
            )

        # Build stats per module
        _mod_stats = []
        lines = ["**📈 Your Quiz Improvement Path**\n"]
        for code, attempts in sorted(qhist.items()):
            avg    = round(sum(a["pct"] for a in attempts) / len(attempts), 1)
            best   = max(a["pct"] for a in attempts)
            latest = attempts[-1]["pct"]
            scores = [a["pct"] for a in attempts]

            if len(attempts) >= 2:
                delta = attempts[-1]["pct"] - attempts[-2]["pct"]
                if delta > 5:     trend_icon = "📈 improving"
                elif delta < -5:  trend_icon = "📉 declining"
                else:             trend_icon = "➡ stable"
            else:
                trend_icon = "🆕 first attempt"

            if avg >= 80:    skill = "🏆 Expert"
            elif avg >= 65:  skill = "✅ Proficient"
            elif avg >= 50:  skill = "🟡 Developing"
            elif avg >= 35:  skill = "⚠️ Needs work"
            else:            skill = "❌ Struggling"

            lines.append(f"**{code}** — {skill} | avg {avg}% | best {best}% | latest {latest}% | {trend_icon}")

            recent = attempts[-5:]
            spark  = " ".join(
                ("🟩" if a["pct"] >= 70 else "🟨" if a["pct"] >= 50 else "🟥")
                for a in recent
            )
            lines.append(f"  {spark} ({'→'.join(str(a['pct'])+'%' for a in recent[-3:])})")

            # Basic advice (will be replaced by GPT narrative below if available)
            if avg < 50:
                lines.append(f"  💡 Try **quiz {code} easy** to build confidence")
            elif avg < 65:
                lines.append(f"  💡 Try **quiz {code} medium** to push past 65%")
            elif avg < 80:
                lines.append(f"  💡 Try **quiz {code} hard** to reach Expert level")
            else:
                lines.append(f"  🏆 You've mastered this module — try a speed challenge!")

            _mod_stats.append({"code": code, "avg": avg, "best": best, "latest": latest,
                               "attempts": len(attempts), "scores": scores, "trend": trend_icon, "skill": skill})

        base_report = "\n".join(lines)

        # GPT narrative: add an overall analysis paragraph
        try:
            from config import get_api_key, get_model
            _api_key = get_api_key()
            if _api_key and _mod_stats:
                from openai import OpenAI as _OAI
                _client = _OAI(api_key=_api_key)
                _stats_str = "\n".join(
                    f"  {s['code']}: scores={s['scores']}, avg={s['avg']}%, "
                    f"best={s['best']}%, trend={s['trend']}, skill={s['skill']}"
                    for s in _mod_stats
                )
                _prompt = (
                    f"You are Akosotto, an AI study buddy. Student name: {fname}.\n\n"
                    f"Here is their quiz performance data:\n{_stats_str}\n\n"
                    "Write a concise (150-200 word) personalised analysis that:\n"
                    "1. Names their strongest and weakest module by code with specific scores\n"
                    "2. Explains what their trend (improving/declining/stable) means for each module\n"
                    "3. Gives 2-3 SPECIFIC, actionable next steps referencing actual quiz commands\n"
                    "   e.g. 'quiz CSY2088 hard' or 'game mode CSY2030'\n"
                    "4. Is encouraging and direct — mention their actual numbers\n"
                    "Use markdown bold for module codes and scores. No generic advice."
                )
                _resp = _client.chat.completions.create(
                    model=get_model(),
                    messages=[{"role": "user", "content": _prompt}],
                    max_tokens=300,
                    temperature=0.4,
                )
                _narrative = _resp.choices[0].message.content.strip()
                return _r(base_report + f"\n\n---\n**🤖 Analysis:**\n{_narrative}", "quiz_improve", mood=mood)
        except Exception:
            pass

        return _r(base_report, "quiz_improve", mood=mood)

    # ── Grade Needed Calculator ──────────────────────────
    if intent == "grade_needed":
        # Parse target from query
        targets = {"first": 70, "1st": 70, "2:1": 60, "2.1": 60, "upper second": 60,
                   "two one": 60, "2:2": 50, "2.2": 50, "lower second": 50,
                   "third": 40, "3rd": 40, "pass": 40}
        t = user_text.lower()
        target_pct = 60  # default 2:1
        target_name = "Upper Second (2:1)"
        for kw, pct in targets.items():
            if kw in t:
                target_pct = pct
                if pct >= 70:   target_name = "First Class"
                elif pct >= 60: target_name = "Upper Second (2:1)"
                elif pct >= 50: target_name = "Lower Second (2:2)"
                else:           target_name = "Third / Pass"
                break

        if user:
            try:
                summary = get_grade_summary(user["id"])
                mods = summary.get("modules", {})
                if mods:
                    current_avg = summary.get("overall", 0) or 0
                    n_done = len(mods)
                    # Estimate total modules for the year
                    raw_year = user.get("year_of_study") or user.get("year") or 1
                    enrolled = get_modules_for_user(user["id"], year=raw_year)
                    n_total = max(len(enrolled), n_done + 1)
                    n_remaining = n_total - n_done
                    if n_remaining > 0:
                        needed = (target_pct * n_total - current_avg * n_done) / n_remaining
                        needed = round(needed, 1)
                        feasible = needed <= 100
                        cls_now = summary.get("classification", "Unknown")
                        msg = (f"**🎯 Grade Calculator — {target_name}**\n\n"
                               f"Current overall average: **{current_avg}%** ({cls_now})\n"
                               f"Modules graded: {n_done} of ~{n_total}\n"
                               f"Modules remaining: ~{n_remaining}\n\n"
                               f"**To achieve {target_name} ({target_pct}%+), you need:**\n"
                               f"**{'✅' if feasible else '⚠️'} {needed}% average** on your remaining assessments.\n\n")
                        if not feasible:
                            msg += "⚠️ _This target may not be achievable based on current grades — but keep going, every mark counts!_"
                        elif needed <= 40:
                            msg += "🎉 _You're already on track — just maintain your current performance!_"
                        elif needed > 75:
                            msg += "💪 _Ambitious target — focus on your weakest modules first._"
                        else:
                            msg += "📖 _Achievable! Keep up consistent effort and review your weak areas._"
                        return _r(msg, "grade_needed", mood=mood)
            except Exception:
                pass

        # No grade data — give general advice
        return _r(
            f"**🎯 Grade Calculator — {target_name} ({target_pct}%+)**\n\n"
            "I need your grade data to calculate this precisely. Add your marks via the **📊 Grades** button, then ask me again!\n\n"
            "**UON Grade Boundaries:**\n"
            "• 🏆 First Class: 70%+\n• ✅ Upper Second (2:1): 60–69%\n"
            "• 🟡 Lower Second (2:2): 50–59%\n• Third: 40–49%",
            "grade_needed", mood=mood
        )

    # ── Memory — Set ─────────────────────────────────────
    if intent == "memory_set":
        if not user:
            return _login_prompt("Memory Notes")
        # Extract the note: text after "remember that", "note that", etc.
        note = re.sub(
            r'^.*(remember that|note that|don.t forget|keep in mind|know that|remember:|note:)\s*',
            '', user_text, flags=re.IGNORECASE
        ).strip()
        if not note or len(note) < 3:
            note = user_text.strip()
        try:
            save_memory_note(user["id"], note)
        except Exception:
            pass
        return _r(
            f"✅ **Noted!** I'll remember:\n> _{note}_\n\n"
            "This will be included in future conversations to personalise my responses.",
            "memory_set", mood=mood
        )

    # ── Memory — Get ─────────────────────────────────────
    if intent == "memory_get":
        if not user:
            return _login_prompt("Memory Notes")
        notes = get_memory_notes(user["id"])
        if not notes:
            return _r(
                "🧠 **My memory for you is currently empty.**\n\n"
                "Tell me things to remember — like your exam dates, subjects you find tricky, "
                "or personal preferences — and I'll carry them across all future chats.\n\n"
                "_Try: \"Remember that I struggle with database normalisation\"_",
                "memory_get", mood=mood
            )
        return _r(f"🧠 **What I remember about you:**\n\n{notes}", "memory_get", mood=mood)

    # ── Memory — Clear ───────────────────────────────────
    if intent == "memory_clear":
        if not user:
            return _login_prompt("Memory Notes")
        clear_memory_notes(user["id"])
        return _r("🗑 **Memory cleared.** I've forgotten everything you asked me to remember. Fresh start!", "memory_clear", mood=mood)

    # ── My Modules ───────────────────────────────────────
    if intent == "my_modules":
        if not user:
            return _login_prompt("Module List")
        # Use personal module list first; fall back to course-linked modules
        try:
            mods = get_personal_modules(user["id"])
        except Exception:
            mods = []
        if not mods:
            return _r(
                "📚 **You haven't added any modules yet.**\n\n"
                "Click the **📘 Modules** tab in the sidebar and use **Add Module** to add your modules (e.g. CSY2088).\n\n"
                "Once added, I'll be able to answer questions about each one!",
                "module_info", mood=mood
            )
        name_bit = f", {fname}" if fname else ""
        lines = [f"📚 **Your Modules{name_bit}:**\n"]
        for m in mods:
            credits_bit  = f"  ·  {m['credits']} credits" if m.get("credits") else ""
            semester_bit = f"  ·  {m['semester']}" if m.get("semester") else ""
            name_display = m['name'] if m['name'] != m['code'] else "(not in database yet)"
            lines.append(f"• **{m['code']}** — {name_display}{credits_bit}{semester_bit}")
        lines.append(f"\n_Ask me about deadlines or a quiz for any module! e.g. 'quiz {mods[0]['code']}'_")
        return _r("\n".join(lines), "module_info", mood=mood)

    # ── Document Query ────────────────────────────────────
    if intent == "doc_query":
        if not user:
            return _login_prompt("Document Query")
        try:
            # Try summaries first
            docs_s = get_documents_for_rag(user["id"])
            # Also try raw text
            raw_pairs = get_all_document_texts(user["id"])
            raw_map = {fname: txt for fname, txt in raw_pairs if txt and txt.strip()}
        except Exception:
            docs_s, raw_map = [], {}
        if not docs_s and not raw_map:
            return _r(
                f"📎 **No documents uploaded yet{', ' + fname if fname else ''}.**\n\n"
                "Upload your assignment brief, module handbooks, or lecture notes using the **📎 Upload Files** button. "
                "Once uploaded, I can answer questions about them!",
                "doc_query", mood=mood
            )
        lines = [f"📄 **Here's what I found in your uploaded documents:**\n"]
        shown = 0
        for d in docs_s[:3]:
            lines.append(f"**{d['filename']}**")
            lines.append(d["summary"])
            raw_map.pop(d["filename"], None)
            lines.append("")
            shown += 1
        # Fill with raw text where no summary exists
        for fname_doc, txt in list(raw_map.items())[:max(0, 3 - shown)]:
            snippet = txt[:1200].strip()
            if snippet:
                lines.append(f"**{fname_doc}** _(extracted text)_")
                lines.append(snippet + ("…" if len(txt) > 1200 else ""))
                lines.append("")
        lines.append("_Add an OpenAI key to get smarter AI-generated summaries of your documents._")
        return _r("\n".join(lines), "doc_query", mood=mood)

    # ── Leaderboard ──────────────────────────────────────
    if intent == "leaderboard":
        try:
            board = get_leaderboard(10)
        except Exception:
            board = []
        if not board:
            return _r("🏆 No leaderboard data yet — start quizzing to earn XP and appear here!", "leaderboard", mood=mood)
        lines = [f"{_mood_prefix(mood)}**🏆 Anonymous XP Leaderboard**\n"]
        medals = ["🥇","🥈","🥉"] + ["🏅"]*7
        for i, row in enumerate(board):
            xp = (row["xp"] if row["xp"] is not None else 0)
            streak = (row["streak_days"] if row["streak_days"] is not None else 0)
            # Level from XP thresholds (simplified)
            lvl = "🐣" if xp<100 else "📚" if xp<300 else "🎓" if xp<600 else "⚡" if xp<1000 else "🔥" if xp<2000 else "🏆"
            lines.append(f"{medals[i]} **#{i+1}** {lvl} {xp} XP | 🔥 {streak}-day streak")
        if user:
            try:
                rank = get_user_rank(user["id"])
                lines.append(f"\n_Your rank: **#{rank['rank']}**_")
            except Exception:
                pass
        lines.append("\n_Names hidden to protect privacy. Earn XP by chatting, quizzing, and daily challenges!_")
        return _r("\n".join(lines), "leaderboard", mood=mood)

    # ── Daily Challenge ───────────────────────────────────
    if intent == "daily_challenge":
        if not user:
            return _login_prompt("Daily Challenge")
        try:
            ch = get_todays_challenge(user["id"])
        except Exception:
            ch = None
        if not ch:
            return _r("🎯 No challenge available today — make sure there are quiz questions in the database!", "daily_challenge", mood=mood)
        if ch["already_done"]:
            result = "✅ Correct!" if ch["correct"] else "❌ Incorrect"
            return _r(
                f"🎯 **Today's challenge is done!** ({result})\n\n"
                "Come back tomorrow for a new question. Keep that streak alive! 🔥\n\n"
                "_Type 'quiz CSY2088' to keep practising in the meantime._",
                "daily_challenge", mood=mood
            )
        q = ch["question"]
        opts = ""
        if q["type"] == "MCQ":
            for letter, key in [("A","option_a"),("B","option_b"),("C","option_c"),("D","option_d")]:
                if q.get(key):
                    opts += f"\n  **{letter}.** {q[key]}"
        elif q["type"] == "TF":
            opts = "\n  **A.** True\n  **B.** False"
        return _r(
            f"🎯 **Daily Challenge — {datetime.now().strftime('%A %d %B')}**\n\n"
            f"_{q.get('topic','General')}_\n\n"
            f"**{q['question_text']}**{opts}\n\n"
            f"_Answer A/B/C/D — worth 30 XP for a correct answer!_",
            "daily_challenge", mood=mood,
            quiz_data={"type":"daily","question_id": q["id"], "q_type": q["type"],
                       "correct_answer": q["correct_answer"], "explanation": q.get("explanation","")}
        )

    # ── Past Papers ───────────────────────────────────────
    if intent == "past_papers":
        code = extract_module_code(user_text)
        if not code:
            return _r(
                "📄 **Past Papers**\n\nWhich module? Try:\n"
                "• _'past papers CSY2088'_\n• _'previous exams for CSY2030'_",
                "past_papers", mood=mood
            )
        try:
            papers = get_past_papers(code)
        except Exception:
            papers = []
        if not papers:
            return _r(
                f"📄 No past papers have been added for **{code}** yet.\n\n"
                "Your admin can add them via the Admin Dashboard → Past Papers.",
                "past_papers", mood=mood
            )
        lines = [f"📄 **Past Papers — {code}**\n"]
        for p in papers:
            year_str = f" ({p['year']})" if p.get("year") else ""
            lines.append(f"• [{p['title']}{year_str}]({p['url']})")
        return _r("\n".join(lines), "past_papers", mood=mood)

    # ── Timetable Clash Detector ──────────────────────────
    if intent == "timetable_clash":
        if not user:
            return _login_prompt("Timetable Clash Detector")
        try:
            clashes = get_timetable_clashes(user["id"])
        except Exception:
            clashes = []
        if not clashes:
            return _r(
                "✅ **No timetable clashes found!** Your schedule looks clean.\n\n"
                "All your sessions are at different times with no overlaps.",
                "timetable_clash", mood=mood
            )
        lines = [f"⚠️ **{len(clashes)} timetable clash{'es' if len(clashes)>1 else ''} detected!**\n"]
        for c in clashes:
            a = c["slot_a"] if isinstance(c["slot_a"], dict) else dict(c["slot_a"])
            b = c["slot_b"] if isinstance(c["slot_b"], dict) else dict(c["slot_b"])
            lines.append(
                f"**{c['day']}:** _{a.get('summary','Session A')}_ ({a['start_time']}–{a['end_time']}) "
                f"overlaps with _{b.get('summary','Session B')}_ ({b['start_time']}–{b['end_time']})"
            )
        lines.append("\n_Contact your timetabling team or personal tutor to resolve conflicts._")
        return _r("\n".join(lines), "timetable_clash", mood=mood)

    # ── Farewell ─────────────────────────────────────────
    if intent == "farewell":
        name_bit = f", {fname}" if fname else ""
        farewells = {
            "stressed": f"Hang in there{name_bit}! 💙 You're doing better than you think. See you next time!",
            "happy":    f"Bye{name_bit}! 🚀 Keep that energy — smash those deadlines!",
            "sad":      f"Take care of yourself{name_bit} 🤍 You've got people rooting for you. See you soon!",
            "confused": f"Hope things feel a bit clearer{name_bit}! 💡 Come back whenever you need — no question is too small.",
            "neutral":  f"Good luck{name_bit}! 👋 Come back anytime — I'm always here. 💪",
        }
        return _r(farewells.get(mood, farewells["neutral"]), "farewell", mood=mood)

    # ── GPT for unknown / open-ended queries ─────────────
    # At this point intent is "unknown" or something not caught above.
    # Route to GPT with full context. Falls back to local if GPT unavailable.
    return _gpt_respond(user_text, session, user, intent, mood)


# ──────────────────────────────────────────────────────────
#  QUIZ ENGINE
# ──────────────────────────────────────────────────────────
def _fmt_q(q: dict, num: int, total: int, time_limit: int = 0) -> dict:
    opts = {}
    if q["type"] == "MCQ":
        opts = {"A":q["option_a"],"B":q["option_b"],"C":q["option_c"],"D":q["option_d"]}
    elif q["type"] == "TF":
        opts = {"A":"True","B":"False"}
    out = {"num":num,"total":total,"topic":q["topic"],"question":q["question_text"],
           "type":q["type"],"options":opts,"difficulty":q["difficulty"]}
    if time_limit:
        out["time_limit"] = time_limit
    return out

def _sd_multiplier(streak: int) -> int:
    """Return the XP multiplier for a given sudden-death streak length."""
    if streak >= 15: return 10
    if streak >= 10: return 5
    if streak >= 6:  return 3
    if streak >= 3:  return 2
    return 1


def _sd_time_limit(streak: int) -> int:
    """Return the per-question time limit (seconds) based on current streak.
    Questions get faster as the player survives longer / multiplier rises."""
    if streak >= 15: return 10   # GOAT MODE — blink and you're dead
    if streak >= 10: return 15   # 5× zone — pressure is on
    if streak >= 6:  return 20   # 3× zone — starting to sweat
    if streak >= 3:  return 25   # 2× zone — slight squeeze
    return 30                    # opening questions — generous


def _sd_milestone(streak: int) -> str:
    """Return a milestone celebration line at key streak thresholds (or empty string)."""
    milestones = {
        3:  "\n\n🔥 **3 IN A ROW!** You've unlocked **2× XP**. Don't crack now...",
        6:  "\n\n💥 **6 IN A ROW!** **3× MULTIPLIER ACTIVE!** You're a menace.",
        10: "\n\n🌟 **10 IN A ROW!** **5× MULTIPLIER!** People are watching. Don't blow it.",
        15: "\n\n👑 **15 IN A ROW! GOAT MODE — 10× XP!** 🐐 Nobody does it like you.",
        20: "\n\n🛸 **20 IN A ROW. ARE YOU EVEN HUMAN??** 🛸 Science needs to study you.",
    }
    return milestones.get(streak, "")


def _handle_quiz_answer(user_text: str, session: dict, user) -> dict:
    # Fetch questions from DB (logged-in) or session cookie (guest)
    if user and session.get("quiz_session_key"):
        qs = get_active_quiz_questions(user["id"], session["quiz_session_key"])
        if not qs:
            session["quiz_active"] = False
            return _r("⚠️ Your quiz session has expired. Start a new one with *quiz CSY2088*.", "chat")
    else:
        qs = session.get("quiz_questions", [])
    idx   = session["quiz_index"]
    q     = qs[idx]
    mood  = session.get("mood", "neutral")
    fname = user["name"].split()[0].capitalize() if user else None
    is_game_mode = session.get("game_mode", False)

    # ── Parse answer ─────────────────────────────────────
    ans = user_text.strip().upper()
    if q["type"] == "TF":
        if re.search(r'\btrue\b', user_text, re.I) or ans == "A": ans = "True"
        elif re.search(r'\bfalse\b', user_text, re.I) or ans == "B": ans = "False"

    correct      = q["correct_answer"]
    correct_text = correct
    if q["type"] == "MCQ":
        correct_text = {"A": q["option_a"], "B": q["option_b"],
                        "C": q["option_c"], "D": q["option_d"]}.get(correct, correct)

    is_correct = False
    if q["type"] == "MCQ":
        if ans in ("A", "B", "C", "D"):
            is_correct = ans == correct
        else:
            is_correct = ans.strip().lower() == correct_text.strip().lower()
    elif q["type"] == "TF":
        is_correct = ans.lower() == correct.lower()
    else:
        is_correct = ans.lower() in correct.lower() or correct.lower() in ans.lower()

    if is_correct:
        session["quiz_score"] += 1

    total     = len(qs)
    mod_code  = session.get("quiz_module", "").split("—")[0].strip()

    # ══════════════════════════════════════════════════════
    #  SUDDEN DEATH PATH
    # ══════════════════════════════════════════════════════
    if is_game_mode:
        streak = session.get("game_streak", 0)

        # ── Server-side timeout check ──────────────────────
        # Frontend sends "TIMEOUT" when countdown hits 0 (auto-submit).
        # Server also double-checks elapsed time as a safety net.
        _sent_at    = session.get("game_question_sent_at", time.time())
        _elapsed    = time.time() - _sent_at
        _time_limit = _sd_time_limit(streak)
        _timed_out  = (user_text.strip().upper() == "TIMEOUT" or
                       _elapsed > (_time_limit + 3))  # +3s grace for network lag
        if _timed_out:
            is_correct = False  # Force wrong-answer path with timeout message

        if not is_correct:
            # ── GAME OVER ─────────────────────────────────
            xp_earned = session.get("game_xp_earned", 0)
            session["quiz_active"] = False

            if user and session.get("quiz_module_id"):
                # Save streak as "score", total questions seen as "total"
                save_quiz_result(user["id"], session["quiz_module_id"],
                                 streak, idx + 1, "sudden_death")
            if user and session.get("quiz_session_key"):
                try:
                    clear_active_quiz(user["id"], session.pop("quiz_session_key"))
                except Exception:
                    pass

            # Personal best for this module in sudden death
            personal_best = streak
            is_new_pb     = False
            if user and session.get("quiz_module_id"):
                try:
                    with get_conn() as _c:
                        _pb = _c.execute(
                            "SELECT MAX(score) FROM quiz_results "
                            "WHERE user_id=? AND module_id=? AND difficulty='sudden_death'",
                            (user["id"], session["quiz_module_id"])
                        ).fetchone()
                        if _pb and _pb[0] is not None:
                            personal_best = int(_pb[0])
                            is_new_pb     = (streak >= personal_best)
                except Exception:
                    pass

            # Title based on streak length
            if streak == 0:  title = "😬 First Blood — one question and out!"
            elif streak < 3: title = "📚 Early Exit — keep studying!"
            elif streak < 6: title = "👍 Decent Run — solid effort"
            elif streak < 10: title = "🔥 On Fire — that was impressive!"
            elif streak < 15: title = "💥 Unstoppable — serious stuff!"
            elif streak < 20: title = "🌟 LEGENDARY — barely human"
            else:             title = "👑 GOAT — you are the problem"

            pb_line = (
                f"\n🏆 _New personal best! Previous was **{personal_best - 1 if is_new_pb and personal_best > 0 else personal_best}**_ 🎉"
                if is_new_pb else
                f"\n📈 _Personal best for this module: **{personal_best}**_"
            )

            _end_header = "⏰ **TIME'S UP!**" if _timed_out else "💥 **GAME OVER!**"
            msg = (
                f"{_end_header}\n"
                f"The answer was **{correct_text}**.\n"
                f"_{q['explanation']}_\n\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"🎯 **Streak:** {streak} question{'s' if streak != 1 else ''} survived\n"
                f"⚡ **XP Earned:** {xp_earned} XP\n"
                f"🏅 **Rating:** {title}"
                f"{pb_line}\n\n"
                f"💪 Think you can beat **{max(streak, personal_best)}**? "
                f"Type **game mode {mod_code}** to run it back!"
            )
            return {"message": msg, "type": "quiz_end", "quiz_data": None,
                    "mood": mood, "score": streak, "total": idx + 1}

        else:
            # ── CORRECT — update streak ───────────────────
            streak += 1
            session["game_streak"] = streak
            mult      = _sd_multiplier(streak)
            xp_this   = streak * 5 * mult
            total_xp  = session.get("game_xp_earned", 0) + xp_this
            session["game_xp_earned"] = total_xp
            milestone = _sd_milestone(streak)

            correct_emojis = ["✅", "🎯", "💡", "🔥", "⚡"]
            em = correct_emojis[min(streak - 1, len(correct_emojis) - 1)]

            session["quiz_index"] += 1

            # ── Survived all questions — PERFECT RUN ──────
            if session["quiz_index"] >= total:
                session["quiz_active"] = False
                if user and session.get("quiz_module_id"):
                    save_quiz_result(user["id"], session["quiz_module_id"],
                                     streak, total, "sudden_death")
                if user and session.get("quiz_session_key"):
                    try:
                        clear_active_quiz(user["id"], session.pop("quiz_session_key"))
                    except Exception:
                        pass
                msg = (
                    f"{em} **CORRECT!**\n_{q['explanation']}_\n\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"🏆 **PERFECT RUN! {streak}/{total} — NOT ONE WRONG!**\n\n"
                    f"You survived every question. That's not normal.\n"
                    f"⚡ **Total XP earned:** {total_xp} XP\n\n"
                    f"🔥 You've conquered this module. Try a harder one — "
                    f"**game mode {mod_code} hard** if you dare."
                )
                return {"message": msg, "type": "quiz_end", "quiz_data": None,
                        "mood": mood, "score": streak, "total": total}

            # ── Continue ──────────────────────────────────
            session["game_question_sent_at"] = time.time()  # restart timer for next question
            next_time_limit = _sd_time_limit(streak)
            streak_bar = "🟩" * min(streak, 10) + ("…" if streak > 10 else "")
            next_q     = qs[session["quiz_index"]]
            _timer_note = f" ⏱️ **{next_time_limit}s** to answer" if next_time_limit else ""
            msg = (
                f"{em} **CORRECT!**{milestone}\n"
                f"_{q['explanation']}_\n\n"
                f"**Streak:** {streak_bar} **{streak}** | "
                f"**{mult}×** XP | ⚡ +{xp_this} XP this answer\n"
                f"_One wrong answer ends it all...{_timer_note}_"
            )
            return {"message": msg, "type": "quiz_answer",
                    "quiz_data": _fmt_q(next_q, session["quiz_index"] + 1, total, time_limit=next_time_limit),
                    "mood": mood}

    # ══════════════════════════════════════════════════════
    #  NORMAL QUIZ PATH
    # ══════════════════════════════════════════════════════
    correct_reactions = {
        "stressed":  ["✅ **Yes!** ", "✅ **Got it!** ", "✅ **One down!** "],
        "happy":     ["✅ **Nailed it!** 🔥 ", "✅ **Boom!** ⚡ ", "✅ **Correct!** 🎯 "],
        "sad":       ["✅ **Yes!** See — you've got this 💙 ", "✅ **Correct!** One step forward 🤍 "],
        "confused":  ["✅ **Correct!** That's one less thing to be confused about! 🧩 ", "✅ **Yes!** You're getting it! 💡 "],
        "neutral":   ["✅ **Correct!** ", "✅ **Well done!** ", "✅ **Right answer!** "],
    }
    wrong_reactions = {
        "stressed":  ["❌ **Not quite —** don't worry, ", "❌ **Almost! —** it's "],
        "happy":     ["❌ **Oops! —** the answer is ", "❌ **Close —** it was "],
        "sad":       ["❌ **Not this time —** but keep going, it's ", "❌ **Almost —** the answer is "],
        "confused":  ["❌ **Not quite —** this is why it's confusing! It's actually ", "❌ **Good try —** the answer is "],
        "neutral":   ["❌ **Nope —** it's ", "❌ **Incorrect —** the answer is "],
    }
    if is_correct:
        fb_start = random.choice(correct_reactions.get(mood, correct_reactions["neutral"]))
        feedback  = f"{fb_start}\n_{q['explanation']}_"
    else:
        fb_start = random.choice(wrong_reactions.get(mood, wrong_reactions["neutral"]))
        feedback  = f"{fb_start}**{correct_text}**.\n_{q['explanation']}_"

    session["quiz_index"] += 1

    if session["quiz_index"] >= total:
        score = session["quiz_score"]
        pct   = int(score / total * 100)
        session["quiz_active"] = False

        if user and session.get("quiz_module_id"):
            save_quiz_result(user["id"], session["quiz_module_id"],
                             score, total, session.get("quiz_difficulty"))
        if user and session.get("quiz_session_key"):
            try:
                clear_active_quiz(user["id"], session.pop("quiz_session_key"))
            except Exception:
                pass

        grade = ("🏆 Outstanding!" if pct >= 80 else
                 "👍 Good effort!"  if pct >= 60 else
                 "📖 Keep revising!" if pct >= 40 else
                 "💡 More practice needed!")
        end_msgs = {
            "stressed": f"\n\n💙 You did great considering how you're feeling, {fname or 'friend'}! Progress is progress.",
            "happy":    f"\n\n🔥 Amazing run, {fname or 'champion'}! You were in the zone!",
            "sad":      f"\n\n💙 Well done for pushing through, {fname or 'friend'}. Small wins matter.",
            "confused": f"\n\n🧩 Great effort, {fname or 'there'}! Every question helps clear the fog.",
            "neutral":  "",
        }
        personal_end = end_msgs.get(mood, "")
        save_note = "\n_Score saved to your profile!_" if user else "\n_Log in to save scores across sessions._"

        difficulty = session.get("quiz_difficulty") or "Medium"
        if pct >= 85:
            next_step = (f"🏆 Aced it! Try **game mode {mod_code}** for the real challenge — "
                         f"one wrong answer ends it!")
        elif pct >= 65:
            next_step = (f"✅ Solid! Try **quiz {mod_code} hard** or go head-to-head in "
                         f"**game mode {mod_code}** — sudden death mode!")
        elif pct >= 45:
            next_step = (f"📖 Getting there! Retry **quiz {mod_code} easy** or type "
                         f"**'what should I study'** for targeted suggestions.")
        else:
            next_step = (f"💡 Practice makes perfect. Try **quiz {mod_code} easy** "
                         f"to rebuild confidence before going for game mode.")

        trend_note = ""
        if user:
            try:
                qhist = get_quiz_history_by_module(user["id"])
                if mod_code in qhist and len(qhist[mod_code]) >= 2:
                    prev_attempts = qhist[mod_code]
                    delta = pct - prev_attempts[-2]["pct"]
                    if delta > 0:   trend_note = f"\n📈 _+{delta}% vs your last attempt — you're improving!_"
                    elif delta < 0: trend_note = f"\n📉 _{delta}% vs last time — keep at it!_"
                    else:           trend_note = f"\n➡ _Same as last time — try a different difficulty!_"
            except Exception:
                pass

        msg = (f"{feedback}\n\n"
               f"━━━━━━━━━━━━━━━━━━\n"
               f"**Quiz Complete!** {score}/{total} ({pct}%) — {grade}"
               f"{personal_end}{save_note}{trend_note}\n\n"
               f"**What's next?** {next_step}")
        return {"message": msg, "type": "quiz_end", "quiz_data": None,
                "mood": mood, "score": score, "total": total}

    next_q = qs[session["quiz_index"]]
    return {"message": feedback, "type": "quiz_answer",
            "quiz_data": _fmt_q(next_q, session["quiz_index"] + 1, total), "mood": mood}

def _r(msg, typ, mood="neutral", **kw):
    return {"message": msg, "type": typ, "quiz_data": None, "mood": mood, **kw}


def _persist(user, chat_session_id, user_text, result):
    """Save a user message + bot reply to persistent DB history (logged-in users only)."""
    if not user or not chat_session_id:
        return
    try:
        save_chat_message(user["id"], chat_session_id, "user", user_text, "chat")
        save_chat_message(user["id"], chat_session_id, "assistant",
                          result.get("message", ""), result.get("type", "chat"))
    except Exception:
        pass  # never crash the chatbot over history persistence
