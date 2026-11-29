"""
Life Admin Agent — Agentware 2026 Submission
Track: Life Admin
Author: Agentware Participant

An autonomous agent that manages your daily tasks:
- Loads tasks from tasks.json
- Uses Gemini AI to analyze, prioritize, and spot deadlines
- Generates a daily action plan + saves report
- Runs in a loop on schedule (every 60 min by default)
- Includes kill-switch via STOP flag file
- Full execution trace logging
"""

import os
import json
import time
import logging
import datetime
import signal
import sys
from pathlib import Path

from groq import Groq
import schedule

# ─── Config ───────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
TASKS_FILE  = BASE_DIR / "tasks.json"
LOG_FILE    = BASE_DIR / "logs" / "agent.log"
REPORT_DIR  = BASE_DIR / "logs"
STOP_FLAG   = BASE_DIR / "STOP"           # touch this file to kill the agent
CHECK_INTERVAL_MIN = 60                    # how often the agent runs (minutes)
MAX_RETRIES = 3

# ─── Logging ──────────────────────────────────────────────────────────────────
# Force UTF-8 on Windows terminal to handle emoji/unicode in log messages
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("LifeAdminAgent")

# ─── Gemini setup ─────────────────────────────────────────────────────────────
API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    log.error("GROQ_API_KEY not set. Get a free key at https://console.groq.com")
    sys.exit(1)

client = Groq(api_key=API_KEY)

# ─── Kill-switch handler ───────────────────────────────────────────────────────
_running = True

def handle_signal(sig, frame):
    global _running
    log.info("⛔ Signal received — agent will stop after current cycle.")
    _running = False

signal.signal(signal.SIGINT,  handle_signal)
signal.signal(signal.SIGTERM, handle_signal)


# ─── Core logic ───────────────────────────────────────────────────────────────

def load_tasks() -> list[dict]:
    """Load tasks from tasks.json. Returns empty list on error."""
    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        tasks = data.get("tasks", [])
        log.info(f"📋 Loaded {len(tasks)} tasks from {TASKS_FILE.name}")
        return tasks
    except FileNotFoundError:
        log.warning(f"{TASKS_FILE} not found — using empty task list.")
        return []
    except json.JSONDecodeError as e:
        log.error(f"tasks.json is malformed: {e}")
        return []


def ask_gemini(prompt: str, attempt: int = 1) -> str:
    """Call Gemini with retry logic. Returns response text."""
    try:
        log.info(f"🤖 Calling Groq (attempt {attempt})...")
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        if attempt < MAX_RETRIES:
            wait = 2 ** attempt
            log.warning(f"Gemini error: {e} — retrying in {wait}s...")
            time.sleep(wait)
            return ask_gemini(prompt, attempt + 1)
        else:
            log.error(f"Gemini failed after {MAX_RETRIES} attempts: {e}")
            return "[AI analysis unavailable — check API key or quota]"


def build_prompt(tasks: list[dict]) -> str:
    now = datetime.datetime.now().strftime("%A, %d %B %Y %H:%M")
    tasks_text = json.dumps(tasks, indent=2, ensure_ascii=False)
    return f"""You are a strict but friendly Life Admin assistant.
Current date/time: {now}

Here are the user's tasks:
{tasks_text}

Please do ALL of the following (use markdown):
1. **Urgent today** — list tasks due today or overdue (with ⚠️)
2. **Priority ranking** — rank ALL tasks from most to least important, with a one-line reason
3. **Quick wins** — tasks that take <15 min (mark with ⚡)
4. **Blocked / waiting** — anything that can't be done yet
5. **Action plan** — a clear 3-step plan for what to focus on RIGHT NOW
6. **Motivational note** — 1 sentence max

Be concise. Total response under 400 words."""


def save_report(content: str) -> Path:
    """Save the AI report to a timestamped file."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = REPORT_DIR / f"report_{ts}.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Life Admin Report\n_Generated: {datetime.datetime.now()}_\n\n")
        f.write(content)
    log.info(f"📄 Report saved → {report_path.name}")
    return report_path


def run_cycle():
    """One full agent cycle: load → analyze → report."""
    log.info("=" * 60)
    log.info("🚀 Starting agent cycle")

    tasks = load_tasks()
    if not tasks:
        log.info("No tasks found. Add tasks to tasks.json and restart.")
        return

    prompt  = build_prompt(tasks)
    result  = ask_gemini(prompt)
    report  = save_report(result)

    # Pretty print to console
    print("\n" + "=" * 60)
    print("📊 LIFE ADMIN AGENT — DAILY BRIEFING")
    print("=" * 60)
    print(result)
    print("=" * 60)
    print(f"✅ Cycle complete. Next run in {CHECK_INTERVAL_MIN} minutes.")
    print(f"   Report: {report}")
    print(f"   Kill switch: create file named 'STOP' in this folder\n")


# ─── Entry point ──────────────────────────────────────────────────────────────

def main():
    log.info("🤖 Life Admin Agent starting up...")
    log.info(f"   Tasks file   : {TASKS_FILE}")
    log.info(f"   Log file     : {LOG_FILE}")
    log.info(f"   Kill switch  : create '{STOP_FLAG.name}' file to stop")
    log.info(f"   Schedule     : every {CHECK_INTERVAL_MIN} minutes")

    # Run immediately on startup
    run_cycle()

    # Schedule recurring runs
    schedule.every(CHECK_INTERVAL_MIN).minutes.do(run_cycle)

    while _running:
        if STOP_FLAG.exists():
            log.info(f"⛔ STOP flag detected — shutting down gracefully.")
            STOP_FLAG.unlink()
            break
        schedule.run_pending()
        time.sleep(5)

    log.info("👋 Life Admin Agent stopped.")


if __name__ == "__main__":
    main()
