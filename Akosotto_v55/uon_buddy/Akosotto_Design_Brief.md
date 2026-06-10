# Akosotto — AI Study Buddy
## Complete Design Brief for UI/UX Review & Redesign

---

## 1. What Is Akosotto?

Akosotto is a web-based AI study companion built for students at the **University of Northampton (UON)**, UK. It runs as a Flask (Python) web app, accessible in any browser — and is installable as a **PWA (Progressive Web App)** on phones and desktops.

The name comes from a beloved character from a Malayalam film — warm, witty, always in your corner.

**Target users:** UON undergraduate and postgraduate students  
**Primary use:** Daily — checking deadlines, asking about modules, revising, casual chat

---

## 2. Current Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python / Flask |
| AI | OpenAI GPT-4o + local SQLite database |
| TTS Voice | ElevenLabs API + Web Speech API fallback |
| Frontend | Pure HTML + CSS + Vanilla JS (single file) |
| Database | SQLite (121 modules, 50 courses, 20 FAQs, 12 campus services) |
| Deployment | Localhost / ngrok / Render.com |

---

## 3. Brand & Visual Identity

### Colours
| Token | Hex | Usage |
|---|---|---|
| Accent (primary) | `#f18f01` | Buttons, highlights, logo, XP bar |
| Accent dark | `#d47e00` | Hover states |
| Dark background | `#0e1117` | Page background (dark mode) |
| Surface | `#11151f` | Chat panel |
| Surface 2 | `#161b27` | Cards, modals |
| Surface 3 | `#1c2333` | Input fields, sidebar items |
| Text primary | `#e2e8f0` | Main text |
| Text secondary | `#94a3b8` | Labels, metadata |
| Text muted | `#64748b` | Placeholders, hints |
| Border | `rgba(255,255,255,0.08)` | Dividers |
| Blue accent | `#60a5fa` | Links, em text |
| Green | `#4ade80` | Success states |
| Red | `#f87171` | Error states |
| Orange streak | `#fb923c` | Streak fire icon |

**Light mode** also supported — swaps to white/grey surfaces with same accent orange.

### Typography
- Font: `'Segoe UI', system-ui, sans-serif`
- Base size: 14–15px
- Headings: bold, 700–800 weight
- Code: monospace, surface3 background, 11px

### Logo
- Square orange tile with rounded corners containing 🤖
- Name: **Akosotto** with a coloured dot after it (`Akosotto.`)
- The dot matches accent orange

---

## 4. App Layout (Current Structure)

```
┌────────────────────────────────────────────────────┐
│  TOPNAV: ☰ Logo | [XP pill] [Name] [Timetable]    │
│          [Sign Out] [🔊 Voice] [🌙 Theme]          │
├──────────────┬─────────────────────────────────────┤
│              │  CHIPS BAR (quick action buttons)   │
│   SIDEBAR    ├─────────────────────────────────────┤
│              │                                     │
│  [Tabs]      │                                     │
│  💬 History  │         CHAT MESSAGES               │
│  📘 Modules  │         (bubbles, avatar)           │
│  📎 Files    │                                     │
│              │                                     │
│  [Module     ├─────────────────────────────────────┤
│   list]      │  MOOD PICKER (😊 😰 😴)            │
│              ├─────────────────────────────────────┤
│  [Study      │  INPUT BAR: [🎤] [textarea] [Send]  │
│   tools]     │                                     │
│  [Campus]    │                                     │
└──────────────┴─────────────────────────────────────┘
```

**Sidebar width:** 240px  
**Mobile:** Sidebar slides in from left via ☰ hamburger. Chat is full-width.

---

## 5. All Current Features

### Authentication
- Register with: Name, Student ID, UON email, course (dropdown), year of study, password
- Login with Student ID + password
- Guest mode (no account needed, limited features)
- Auto-login after registration

### Chat
- Hybrid AI: local database answers first (fast, accurate), GPT for open-ended questions
- Markdown rendering (`**bold**`, `*italic*`, `` `code` ``, links)
- Intent detection: module info, deadlines, timetable, quiz, campus services, GK, casual
- Persistent chat history across sessions (stored in SQLite)
- Multiple chat sessions (new chat button)
- Delete individual messages

### Modules Panel (sidebar)
- Dynamically loads the user's real enrolled modules from the DB
- Grouped by year, current year tagged
- Tap any module → sends "tell me about CSY####" to chat
- Guests see a sign-in prompt

### Files (RAG)
- Upload PDF, PPTX, DOCX, TXT lecture notes
- Files are summarised by GPT on upload (one-time cost)
- Summaries injected into GPT's context when asking questions
- Link files to specific module codes
- View, manage and delete uploaded files

### Timetable
- Upload `.ics` file from NILE (UON's VLE)
- Parsed and stored in DB
- Ask "what's on today?" / "timetable Monday" for personalised schedule

### Voice
- **Input:** Web Speech API microphone button
- **Output:** ElevenLabs TTS (API key required) or browser speech synthesis
- Toggle play/pause per message
- Global floating ⏹ stop button
- Emojis stripped before TTS so they don't get read aloud
- Voice ID not exposed in UI

### Quiz & Games
- Multiple choice quizzes per module
- Easy / Medium / Hard difficulty
- Speed game mode (fast-fire questions)
- Score tracking with history
- XP awarded for correct answers

### Onboarding
- Start-of-semester prompt to upload timetable + assignment docs
- Semester-aware (triggers each new Autumn/Spring semester)
- Dismissable with skip

### Gamification (NEW — v15)
- **XP system:** earn points for login, chatting, quiz answers, file uploads
- **9 levels:** 🐣 Fresher → 📚 First Year → 💡 Sophomore → 🔥 Third Year → ⚡ Final Year → 🎓 Graduate → 🧠 Postgrad → 🏆 Dean's List → 👑 UON Legend
- **Streaks:** daily login streak with fire counter
- **Milestone bonuses:** 7-day streak = +50 XP, 30-day = +200 XP
- **XP bar** in nav header (live, updates per message)
- **Level-up toast** notification
- **Longest streak** tracked

### Morning Card (NEW — v15)
- Appears once per day on first open
- Shows: personalised greeting, today's date, timetable for the day, upcoming deadlines (colour-coded urgency), streak + XP + level, daily motivational quote
- Tap the XP pill in the nav to reopen it anytime

### Memory (NEW — v15)
- Bot remembers personal notes across sessions
- Injected into GPT's system prompt so it can reference past conversations

### PWA (NEW — v15)
- `manifest.json` + service worker installed
- "Add to Home Screen" install banner appears after 10 seconds
- Offline fallback (cached pages)
- Push notification infrastructure ready (needs VAPID keys to activate)

### UON Knowledge Base (in system prompt)
The bot knows in detail:
- All campus buildings, services, food, sports
- Every key contact (email + phone): Student Hub, IT, Wellbeing, Library, Disability, Careers, Finance, Security
- Full academic policies: late submission, extenuating circumstances, grade boundaries, AI policy, Harvard referencing, appeals
- Student support: ASSIST counselling, Nightline, food bank, hardship fund
- Local Northampton info: transport, NHS, town centre, cost of living
- NILE, Office 365, printing

---

## 6. UI Components Inventory

| Component | Description |
|---|---|
| `.topnav` | 56px fixed header with logo, XP pill, user controls |
| `.sidebar` | 240px collapsible panel with 3 tabs |
| `.sb-tab` | Tab buttons: History / Modules / Files |
| `.hist-item` | Chat session history item |
| `.sb-module` | Module row with level tag + name |
| `.sb-action` | Quick action button in sidebar |
| `.chat-panel` | Main chat area, flex column |
| `.chips-bar` | Horizontal scrollable quick-action chips |
| `.msg-row.bot` | Bot message row with 🤖 avatar |
| `.msg-row.user` | User message row |
| `.bubble` | Message content container |
| `.msg-actions` | 🔊 Speak + 🗑 Delete buttons under bubble |
| `.typing-bubble` | Animated 3-dot loading indicator |
| `.voice-status` | Recording indicator bar |
| `.mood-row` | Emoji mood picker above input |
| `.input-bar` | Message input + mic + send |
| `.xp-pill` | Streak 🔥 + XP bar + level emoji in nav |
| `.morning-overlay` | Full-screen daily briefing card |
| `.morning-card` | Card with stats, timetable, deadlines, quote |
| `.onboard-card` | Semester onboarding prompt in chat |
| `.guest-card` | Login/register prompt for guests |
| `.score-bar` | Quiz result score display |
| `.overlay` + `.modal-box` | Generic modal system |

---

## 7. Modals

| Modal ID | Purpose |
|---|---|
| `tt-modal` | Upload timetable .ics file |
| `doc-modal` | Upload lecture notes / assignment docs |
| `voice-modal` | ElevenLabs API key + voice ID input |
| `confirm-modal` | Generic confirm/cancel dialog |

---

## 8. Mobile Behaviour

- **Breakpoint:** 640px
- Sidebar hidden off-screen, opens via ☰ hamburger button
- Sidebar closes when tapping backdrop or selecting an item
- Nav compacts: username hidden, buttons smaller
- Bubbles use 90% width
- Chips bar scrolls horizontally (no wrap)
- Morning card + modals fit screen
- Input bar + send/mic buttons sized for thumbs

---

## 9. Colour Coding Used in UI

| Colour | Meaning |
|---|---|
| Orange `#f18f01` | Primary actions, XP, accent |
| Green `#4ade80` | Success, "all done", timetable uploaded |
| Red `#f87171` | Errors, urgent deadlines (≤3 days) |
| Yellow `#fb923c` | Streak fire, warnings |
| Blue `#60a5fa` | Links, info |
| 🔴 pill | Deadline ≤3 days |
| 🟡 pill | Deadline ≤7 days |
| 🟢 pill | Deadline >7 days |

---

## 10. Planned Features (Not Yet Built)

These were brainstormed and agreed — not yet implemented:

### Quiz Gamification Extensions
- Daily challenge (one question per day from enrolled modules)
- Boss battle mode (hard exam prep round)
- Friend challenge (send quiz link to teammate)
- Leaderboard

### Push Notifications
- 8am daily briefing (needs VAPID keys + subscription endpoint)
- "You haven't studied X in 3 days" reminders
- Pre-exam revision plan prompts

### Email Digest
- Daily morning email to UON email address
- Schedule summary + upcoming deadlines + streak status

### Self-Correction
- Before sending GPT answers about UON-specific topics, cross-check against local DB
- Auto-correct silently when DB has the right answer
- Add ⚠️ "verify on NILE" flag to GPT-only UON answers

### Revision Planner
- "My exam is in 7 days, make me a revision plan"
- Auto-generate a timetabled study schedule from uploaded notes

---

## 11. Design Challenges to Solve

1. **Mobile nav is cramped** — XP pill + user name + 4 buttons at 375px width
2. **Sidebar on mobile** — currently slides in as overlay; could become a bottom sheet instead
3. **Morning card** — needs to feel delightful, not like an alert
4. **Chat bubbles** — bot and user look too similar in light mode
5. **Chips bar** — 10+ chips is overwhelming on first open
6. **Onboarding flow** — semester card inside chat feels buried
7. **XP/Level visibility** — users may not notice the XP pill or understand the level system
8. **Empty states** — no modules, no history, no files panels need better empty state design
9. **Quiz UI** — answer buttons are basic, no animations on correct/wrong
10. **Voice button** — 🔊 icon is too small on mobile, hard to tap

---

## 12. Suggested Design Outputs

When using this brief with a design tool, you could ask for:

- **Full mobile redesign** — bottom navigation bar replacing sidebar tabs, full-screen chat
- **Morning card redesign** — more visual, card-stack style with swipe to dismiss
- **Gamification UI** — XP level-up screen, streak celebration, leaderboard table
- **Quiz redesign** — game-show style answer buttons, progress bar, animations
- **Onboarding flow** — step-by-step welcome screens for new users
- **Landing page** — public-facing homepage at `/` before login
- **Component library** — buttons, inputs, cards, badges in the Akosotto style
- **Dark + light mode comparison** — same screen in both themes
- **Notification design** — what push notifications look like on Android/iOS

---

## 13. Sample Prompts to Use in Claude/Design Tools

Copy any of these as a starting prompt:

```
Using the Akosotto design brief, redesign the mobile chat interface. 
The sidebar should become a bottom navigation bar. The chat should 
be full-screen. Keep the brand colours (#f18f01 orange accent, 
dark #0e1117 background). Show the XP/streak display and morning 
card trigger. Output as a high-fidelity HTML mockup.
```

```
Design a level-up celebration screen for Akosotto. The student 
has just reached "Third Year 🔥" (800 XP). Show their new badge, 
XP progress to next level, a short achievement message, and a 
confetti animation. Use the orange #f18f01 brand colour on dark 
background. Output as HTML.
```

```
Design a quiz game UI for Akosotto. 4 multiple choice answer 
buttons, a question counter, a timer, and a score. When you tap 
correct: green flash + +25 XP popup. Wrong: red shake. Keep the 
dark UI (#0e1117 background, #f18f01 accent). Output as HTML.
```

```
Redesign the Akosotto morning card as a swipeable daily briefing. 
Show: greeting with name, today's classes, next deadline with 
days remaining, streak count, and a motivational quote. 
Make it feel like a friendly app notification card, not a modal.
Output as HTML.
```

---

*Built by Alan Biju, Jamshad Ali, Mohammed Zhaman & Hussaif — CSY2088 Group Project (AI) | UON 2025-26*
