# Architecture — Life Admin Agent

## Design Philosophy

> "An agent you can walk away from."

The agent must work without any human in the loop after the initial `python agent.py` command. Every design decision flows from this.

---

## Component Diagram

```
┌─────────────────────────────────────────────────────┐
│                   agent.py (main loop)               │
│                                                     │
│  ┌──────────┐    ┌──────────────┐    ┌───────────┐  │
│  │ tasks.   │───▶│ build_prompt │───▶│  Gemini   │  │
│  │ json     │    │  ()          │    │  API      │  │
│  └──────────┘    └──────────────┘    └─────┬─────┘  │
│                                            │        │
│  ┌──────────┐    ┌──────────────┐          │        │
│  │ logs/    │◀───│ save_report  │◀─────────┘        │
│  │ *.md     │    │  ()          │                   │
│  └──────────┘    └──────────────┘                   │
│                                                     │
│  ┌────────────────────────────────────────────────┐  │
│  │  schedule loop (every 60 min)                  │  │
│  │  Kill switch: STOP file | SIGINT | SIGTERM      │  │
│  └────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

---

## Autonomy & Safety Features

| Feature | Implementation |
|---------|---------------|
| Scheduled execution | `schedule` library — runs every N minutes |
| Retry on API failure | Exponential backoff, max 3 attempts |
| Kill switch (file) | Checks for `STOP` file each loop tick |
| Kill switch (signal) | SIGINT / SIGTERM handler sets `_running = False` |
| Malformed input | JSON errors caught, agent continues with empty list |
| Full trace | All events logged to `logs/agent.log` with timestamps |

---

## Task Schema

```json
{
  "id": 1,
  "title": "string — task name",
  "category": "finance | health | work | admin | personal",
  "due": "YYYY-MM-DD or null",
  "priority": "critical | high | medium | low",
  "estimated_minutes": 30,
  "notes": "optional free text"
}
```

---

## AI Prompt Design

The prompt asks Gemini to output 6 sections in one call:
1. Urgent today (overdue / due today)
2. Full priority ranking with reasons
3. Quick wins (<15 min)
4. Blocked tasks
5. 3-step action plan for right now
6. Motivational note

Capped at 400 words to keep output scannable.

---

## Extending the Agent

- **Add more task sources**: Replace `load_tasks()` to pull from Google Tasks, Notion, or a local SQLite DB
- **Add notifications**: After `save_report()`, call a Telegram/email API
- **Multi-agent**: Add a "checker" agent that verifies tasks were completed
