# Akosotto 🤖

> **AI Study Buddy for University of Northampton students**

Akosotto is a web-based AI companion built with Python/Flask. It answers questions about modules, deadlines, and campus services — and learns from your own uploaded lecture notes. Installable as a PWA on any device.

---

## Features

**Chat & AI**
- Hybrid answers: local database first (fast), GPT-4o for open-ended questions
- Intent detection for modules, deadlines, timetable, quizzes, campus services, and casual chat
- Persistent chat history across sessions
- Markdown rendering in chat bubbles

**Timetable**
- Upload your `.ics` file from NILE
- Ask "what's on today?" or "timetable Monday" for your personalised schedule

**File Upload (RAG)**
- Upload PDF, PPTX, DOCX, or TXT lecture notes
- GPT summarises them on upload; summaries are injected into context when you ask questions
- Link files to specific module codes

**Modules**
- Sidebar loads your enrolled modules from the database
- Tap any module to instantly ask about it

**Voice**
- Microphone input via Web Speech API
- TTS output via ElevenLabs (with browser speech synthesis as fallback)

**Gamification**
- XP system: earn points for logins, chats, quiz answers, and uploads
- 9 levels from 🐣 Fresher to 👑 UON Legend
- Daily login streaks with milestone bonuses (7-day = +50 XP, 30-day = +200 XP)

**Morning Card**
- Daily briefing on first open: today's timetable, upcoming deadlines, streak, level, and a motivational quote

**Quiz**
- Multiple choice quizzes per module (Easy / Medium / Hard)
- Speed mode, score history, and XP rewards

**PWA**
- Add to Home Screen on Android/iOS
- Offline fallback via service worker

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python / Flask |
| AI | OpenAI GPT-4o |
| TTS | ElevenLabs API + Web Speech API fallback |
| Database | SQLite (121 modules, 50 courses, 20 FAQs, 12 campus services) |
| Frontend | HTML + CSS + Vanilla JS |
| Deployment | Render.com / localhost + ngrok |

---

## Setup

**Prerequisites:** Python 3.10+, an OpenAI API key, and optionally an ElevenLabs API key.

```bash
git clone https://github.com/Alanbiju433/akosotto.git
cd akosotto/Akosotto_v55/uon_buddy
pip install -r requirements.txt
```

Set your environment variables:

```
OPENAI_API_KEY=your_key_here
ELEVENLABS_API_KEY=your_key_here   # optional
```

Then run:

```bash
python run.py
```

Open `http://localhost:5000` in your browser. Or double-click `install_and_run.bat` on Windows.

**Deploy to Render:** a `render.yaml` is included — connect the repo and deploy directly.

---

## Project Structure

```
Akosotto_v55/uon_buddy/
├── app.py            # Flask routes
├── chatbot.py        # AI logic and intent detection
├── database.py       # SQLite helpers
├── doc_parser.py     # PDF/PPTX/DOCX ingestion
├── ics_parser.py     # Timetable .ics parsing
├── mailer.py         # Email digest
├── scheduler.py      # Scheduled tasks
├── seed_data.py      # DB seed (modules, FAQs, services)
├── config.py         # App config
├── templates/        # Jinja2 HTML templates
├── static/           # CSS, JS, icons, manifest
├── requirements.txt
└── render.yaml
```

---

## Branding

| Token | Hex | Usage |
|---|---|---|
| Accent | `#f18f01` | Buttons, XP bar, logo |
| Background | `#0e1117` | Page (dark mode) |
| Surface | `#11151f` | Chat panel |
| Text | `#e2e8f0` | Main text |

Light mode is also supported.

---

## Team

Built by **Alan Biju**, Jamshad Ali, Mohammed Zhaman & Hussaif  
CSY2088 Group Project — University of Northampton, 2025–26
