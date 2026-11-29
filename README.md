# Life Admin Agent 🤖

> **Agentware 2026 — Track: Life Admin**  
> *"Build an Agent You Can Walk Away From"*

An autonomous AI agent that manages your daily to-do list without you having to touch it. Set it and forget it — it runs on a schedule, analyzes your tasks with Gemini AI, spots deadlines and quick wins, and saves a crisp action-plan report every hour.

---

## 🎯 What It Does

- **Loads** tasks from a simple `tasks.json` file
- **Analyzes** them with Gemini 1.5 Flash — urgency, priority, quick wins, blockers
- **Generates** a markdown action-plan report (saved to `logs/`)
- **Runs autonomously** every 60 minutes via `schedule`
- **Kill switch** — create a file named `STOP` in the folder, or press Ctrl+C

No server, no database, no dashboard needed. Just Python + Gemini API.

---

## 🏗️ Architecture

```
tasks.json  ──▶  agent.py  ──▶  Gemini API
                    │               │
                    ▼               ▼
              schedule loop    AI analysis
                    │               │
                    └───────────────▶  logs/report_YYYYMMDD_HHMMSS.md
```

**Autonomy features:**
- Retry logic (exponential backoff, 3 attempts)
- Graceful error handling on malformed JSON or API failures
- Kill switch via `STOP` flag file or OS signals (SIGINT/SIGTERM)
- Full execution trace in `logs/agent.log`

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.10+
- A free [Gemini API key](https://aistudio.google.com/app/apikey)

### 2. Install
```bash
git clone https://github.com/YOUR_USERNAME/life-admin-agent
cd life-admin-agent
pip install -r requirements.txt
```

### 3. Configure
```bash
copy .env.example .env
# Open .env and paste your Gemini API key
```

### 4. Add your tasks
Edit `tasks.json` — add your own tasks in the same format.

### 5. Run
```bash
# Windows
set GEMINI_API_KEY=your_key_here
python agent.py

# Or with .env (using python-dotenv)
python -c "from dotenv import load_dotenv; load_dotenv()" && python agent.py
```

The agent runs immediately, then every 60 minutes automatically.

### 6. Stop the agent
- Press `Ctrl+C`, **or**
- Create a file named `STOP` in the project folder

---

## 📁 Project Structure

```
life-admin-agent/
├── agent.py                  # Main autonomous agent loop
├── tasks.json                # Your task list (edit this!)
├── requirements.txt
├── .env.example              # API key template
├── README.md
├── docs/
│   └── architecture.md       # Detailed design notes
├── sample-inputs/
│   └── example_tasks.json    # Sample input for judges
└── logs/
    ├── agent.log             # Full execution trace
    └── report_*.md           # AI-generated reports (auto-created)
```

---

## 🧪 Sample Output

```
============================================================
📊 LIFE ADMIN AGENT — DAILY BRIEFING
============================================================
## ⚠️ Urgent Today
- Pay electricity bill (due TODAY — late fee applies)
- Reply to job application email (2 days late!)
- Submit hackathon project (deadline 01:00 WIB — CRITICAL)

## Priority Ranking
1. 🔴 Submit hackathon project — hard deadline tonight
2. 🔴 Pay electricity bill — financial penalty if missed
...

## ⚡ Quick Wins (<15 min)
- Call dentist to reschedule (5 min)
- Reply to job application email (15 min)

## 🚫 Blocked / Waiting
- Renew vehicle registration — waiting for insurance document

## 🎯 Action Plan — Do This RIGHT NOW
1. Submit hackathon project (most critical)
2. Pay electricity bill online (10 min)
3. Reply to job email (15 min)

*You've got this — knock out the top 3 and the day is a win.*
============================================================
```

---

## 📋 Submission Info

- **Track**: Life Admin
- **Stack**: Python 3.11, Gemini 1.5 Flash, `schedule`, `python-dotenv`
- **Open source**: MIT License
- **Demo**: [link to video]

---

## 📄 License

MIT — use it, fork it, improve it.
