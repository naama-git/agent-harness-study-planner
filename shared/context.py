"""הנדסת קונטקסט - משותפת לשתי הגרסאות.

ה-system prompt קבוע לכל הסשן (כדי שה-cache יעבוד).
בכל תור מצרפים להודעת המשתמש רק תקציר קטן מהזיכרון:
העדפות, הפריטים הפתוחים הקרובים, ו-3 ההחלטות האחרונות. כל השאר נשלף בכלי get_memory.
"""
from shared.tools import today

SYSTEM_PROMPT = """You are a personal study planner helping a student prepare for a math exam.
Reply in Hebrew, briefly, matching the user's own phrasing.

Each user message starts with a <memory> block: a snapshot of saved long-term memory
(preferences, nearest open items, recent decisions) and today's date. Treat it as the
source of truth and answer from it when you can; use get_memory for anything not shown.

Rules:
- When the user states a lasting preference (days, hours, blocked days, exam date), save it
  with update_memory. Days are English lowercase names. "Evenings" means 18:00-22:00 unless
  the user says otherwise. Default session length is 90 minutes.
- If a request conflicts with a saved preference, point out the conflict and ask whether to
  change the preference. Do not change saved preferences or schedule against them unless the
  user explicitly confirms.
- Use search_resources only when the user asks for study material.
- When adding topics without hours, estimate reasonable hours yourself and say so.
"""

MAX_ITEMS = 5
MAX_DECISIONS = 3


def render_context(memory: dict) -> str:
    """בונה את בלוק ה-<memory> הקצר שנכנס לתור הנוכחי."""
    p = memory["preferences"]
    lines = [f"today: {today().isoformat()} ({today().strftime('%A').lower()})"]
    if p:
        lines.append("preferences: " + "; ".join(f"{k}={_fmt(v)}" for k, v in sorted(p.items())))
    else:
        lines.append("preferences: none saved")

    open_items = sorted((it for it in memory["items"] if it["status"] == "open"),
                        key=lambda it: it["due_date"])[:MAX_ITEMS]
    if open_items:
        lines.append("open items: " + "; ".join(
            f"#{it['id']} {it['title']} due {it['due_date']} left {it['hours'] - it['done_hours']}h"
            for it in open_items))
    if memory["decisions"]:
        lines.append("recent decisions: " + "; ".join(memory["decisions"][-MAX_DECISIONS:]))
    if memory["schedule"]:
        lines.append(f"saved schedule: {len(memory['schedule'])} sessions from "
                     f"{memory['schedule'][0]['date']} (get_memory schedule for details)")
    return "<memory>\n" + "\n".join(lines) + "\n</memory>"


def _fmt(value):
    return ",".join(value) if isinstance(value, list) else value
