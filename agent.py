"""
Life Admin Agent — Agentware 2026 Submission
Track: Life Admin
Author: Agentware Participant

Autonomous agent that manages daily tasks — NO external API needed:
- Loads tasks from tasks.json
- Rule-based AI engine: urgency detection, priority scoring, quick-win finder
- Generates a rich daily action-plan report (markdown)
- Runs every 60 min on schedule — zero human intervention
- Kill-switch via STOP flag file or Ctrl+C
- Full execution trace logging
"""

import json
import time
import logging
import datetime
import signal
import sys
from pathlib import Path

import schedule

# ─── Config ───────────────────────────────────────────────────────────────────
BASE_DIR           = Path(__file__).parent
TASKS_FILE         = BASE_DIR / "tasks.json"
LOG_FILE           = BASE_DIR / "logs" / "agent.log"
REPORT_DIR         = BASE_DIR / "logs"
STOP_FLAG          = BASE_DIR / "STOP"
CHECK_INTERVAL_MIN = 60
QUICK_WIN_MINS     = 15      # tasks under this are "quick wins"

# ─── Logging (UTF-8 safe on Windows) ─────────────────────────────────────────
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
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

# ─── Kill-switch ──────────────────────────────────────────────────────────────
_running = True

def handle_signal(sig, frame):
    global _running
    log.info("STOP signal received — finishing current cycle then exiting.")
    _running = False

signal.signal(signal.SIGINT,  handle_signal)
signal.signal(signal.SIGTERM, handle_signal)


# ─── Task loader ──────────────────────────────────────────────────────────────
def load_tasks() -> list[dict]:
    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        tasks = data.get("tasks", [])
        log.info(f"[LOAD] {len(tasks)} tasks loaded from {TASKS_FILE.name}")
        return tasks
    except FileNotFoundError:
        log.warning("[LOAD] tasks.json not found — empty task list.")
        return []
    except json.JSONDecodeError as e:
        log.error(f"[LOAD] tasks.json malformed: {e}")
        return []


# ─── Rule-based AI engine ─────────────────────────────────────────────────────
PRIORITY_SCORE = {"critical": 4, "high": 3, "medium": 2, "low": 1}

def parse_due(due_str) -> datetime.date | None:
    if not due_str:
        return None
    try:
        return datetime.date.fromisoformat(due_str)
    except ValueError:
        return None

def score_task(task: dict, today: datetime.date) -> int:
    """Higher score = more urgent."""
    score = PRIORITY_SCORE.get(task.get("priority", "low"), 1) * 10
    due = parse_due(task.get("due"))
    if due:
        days_left = (due - today).days
        if days_left < 0:
            score += 50   # overdue
        elif days_left == 0:
            score += 40   # due today
        elif days_left <= 2:
            score += 20
        elif days_left <= 7:
            score += 10
    return score

def analyze(tasks: list[dict]) -> dict:
    today = datetime.date.today()
    scored = sorted(tasks, key=lambda t: score_task(t, today), reverse=True)

    urgent, quick_wins, blocked, normal = [], [], [], []
    for t in scored:
        due = parse_due(t.get("due"))
        mins = t.get("estimated_minutes", 999)
        notes = (t.get("notes") or "").lower()

        is_overdue_or_today = due and (due - today).days <= 0
        is_blocked = any(w in notes for w in ["waiting", "blocked", "wait for", "need to wait"])
        is_quick   = mins <= QUICK_WIN_MINS

        if is_overdue_or_today and not is_blocked:
            urgent.append(t)
        if is_blocked:
            blocked.append(t)
        if is_quick and not is_blocked:
            quick_wins.append(t)
        if not is_overdue_or_today and not is_blocked:
            normal.append(t)

    return {
        "today": today,
        "ranked": scored,
        "urgent": urgent,
        "quick_wins": quick_wins,
        "blocked": blocked,
        "normal": normal,
    }

def format_task(t: dict, today: datetime.date, prefix: str = "-") -> str:
    due = parse_due(t.get("due"))
    mins = t.get("estimated_minutes")
    due_label = ""
    if due:
        diff = (due - today).days
        if diff < 0:
            due_label = f" [OVERDUE {abs(diff)}d]"
        elif diff == 0:
            due_label = " [DUE TODAY]"
        else:
            due_label = f" [in {diff}d]"
    time_label = f" (~{mins} min)" if mins else ""
    notes = t.get("notes", "")
    notes_label = f" — {notes}" if notes else ""
    return f"{prefix} {t['title']}{due_label}{time_label}{notes_label}"


def build_report(tasks: list[dict]) -> str:
    now     = datetime.datetime.now()
    result  = analyze(tasks)
    today   = result["today"]
    lines   = []

    lines.append(f"# Life Admin Agent — Daily Briefing")
    lines.append(f"_Generated: {now.strftime('%A, %d %B %Y at %H:%M')}_")
    lines.append(f"_Total tasks loaded: {len(tasks)}_\n")

    # 1. Urgent / Overdue
    lines.append("## ⚠️  Urgent — Act Today")
    if result["urgent"]:
        for t in result["urgent"]:
            lines.append(format_task(t, today, "  -"))
    else:
        lines.append("  _No tasks overdue or due today. Nice!_")

    # 2. Priority Ranking
    lines.append("\n## 📊 Full Priority Ranking")
    priority_reasons = {
        "critical": "Critical priority",
        "high":     "High priority",
        "medium":   "Medium priority",
        "low":      "Low priority",
    }
    for i, t in enumerate(result["ranked"], 1):
        due    = parse_due(t.get("due"))
        reason = priority_reasons.get(t.get("priority", "low"), "Low priority")
        if due:
            diff = (due - today).days
            if diff < 0:
                reason += f", overdue by {abs(diff)} days"
            elif diff == 0:
                reason += ", due today"
            elif diff <= 3:
                reason += f", due in {diff} days"
        lines.append(f"  {i}. **{t['title']}** — {reason}")

    # 3. Quick Wins
    lines.append("\n## ⚡ Quick Wins  (<15 min)")
    if result["quick_wins"]:
        for t in result["quick_wins"]:
            lines.append(format_task(t, today, "  -"))
    else:
        lines.append("  _No quick wins found._")

    # 4. Blocked
    lines.append("\n## 🚫 Blocked / Waiting")
    if result["blocked"]:
        for t in result["blocked"]:
            lines.append(format_task(t, today, "  -"))
    else:
        lines.append("  _Nothing blocked._")

    # 5. Action Plan
    lines.append("\n## 🎯 Action Plan — Do This RIGHT NOW")
    top3 = (result["urgent"] + result["quick_wins"] + result["normal"])[:3]
    for i, t in enumerate(top3, 1):
        lines.append(f"  {i}. {t['title']}")
    if not top3:
        lines.append("  _All caught up — keep it up!_")

    # 6. Motivational note
    total_urgent = len(result["urgent"])
    if total_urgent == 0:
        note = "No fires today — stay proactive and tackle the ranked list."
    elif total_urgent == 1:
        note = f"One urgent task standing between you and a clear day — knock it out first."
    else:
        note = f"{total_urgent} urgent tasks demand your focus — start with #1 and don't stop."
    lines.append(f"\n---\n_{note}_")

    return "\n".join(lines)


# ─── Save report ──────────────────────────────────────────────────────────────
def save_report(content: str) -> Path:
    ts          = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = REPORT_DIR / f"report_{ts}.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)
    log.info(f"[SAVE] Report -> {report_path.name}")
    return report_path


# ─── Main cycle ───────────────────────────────────────────────────────────────
def run_cycle():
    log.info("=" * 60)
    log.info("[CYCLE] Starting agent cycle")

    tasks = load_tasks()
    if not tasks:
        log.info("[CYCLE] No tasks — add tasks to tasks.json")
        return

    log.info("[ANALYZE] Running rule-based priority engine...")
    report_text = build_report(tasks)
    report_path = save_report(report_text)

    print("\n" + "=" * 60)
    print("  LIFE ADMIN AGENT -- DAILY BRIEFING")
    print("=" * 60)
    print(report_text)
    print("=" * 60)
    print(f"[OK] Cycle complete. Next run in {CHECK_INTERVAL_MIN} min.")
    print(f"     Report: {report_path}")
    print(f"     Kill switch: create a file named STOP in this folder\n")
    log.info("[CYCLE] Done.")


# ─── Entry point ──────────────────────────────────────────────────────────────
def main():
    log.info("[BOOT] Life Admin Agent v1.0 starting...")
    log.info(f"[BOOT] Tasks   : {TASKS_FILE}")
    log.info(f"[BOOT] Logs    : {LOG_FILE}")
    log.info(f"[BOOT] Schedule: every {CHECK_INTERVAL_MIN} minutes")
    log.info(f"[BOOT] Kill sw : create STOP file, or press Ctrl+C")

    run_cycle()

    schedule.every(CHECK_INTERVAL_MIN).minutes.do(run_cycle)

    while _running:
        if STOP_FLAG.exists():
            log.info("[STOP] STOP flag detected — shutting down.")
            STOP_FLAG.unlink(missing_ok=True)
            break
        schedule.run_pending()
        time.sleep(5)

    log.info("[BOOT] Agent stopped. Goodbye.")


if __name__ == "__main__":
    main()
