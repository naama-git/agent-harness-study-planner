"""הכלים של הסוכן - משותפים לשתי הגרסאות.

כל כלי הוא פונקציית פייתון רגילה שמקבלת את הזיכרון ואת הקלט מהמודל
ומחזירה מחרוזת קצרה (פלט קומפקטי = פחות טוקנים בתור הבא).
קלט לא תקין -> ToolError, וה-harness מחזיר אותו למודל עם is_error.

ארבעת הכלים מהאפיון: add_study_item, build_weekly_schedule, search_resources, log_progress.
שני כלי זיכרון נוספים: update_memory (שמירת העדפות והחלטות) ו-get_memory
(שליפת מה שלא נכנס לקונטקסט). בלעדיהם לסוכן אין דרך לשמור העדפה כמו "לא בשבת".
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

from shared import memory_store


class ToolError(Exception):
    """שגיאה שחוזרת למודל (is_error=True) כדי שיתקן את עצמו."""


DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]  # לפי date.weekday()
PREF_KEYS = {"study_days", "start_time", "end_time", "session_minutes", "blocked_days", "exam_date"}


def today() -> date:
    # אפשר לקבע את התאריך (לבדיקות ולריצות שחוזרות על עצמן)
    fixed = os.environ.get("STUDY_PLANNER_TODAY")
    return date.fromisoformat(fixed) if fixed else date.today()


# ---------- עזרי ולידציה ----------

def _parse_date(value, field) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ToolError(f"{field} must be YYYY-MM-DD, got {value!r}")


def _parse_time(value, field) -> datetime:
    try:
        return datetime.strptime(str(value), "%H:%M")
    except ValueError:
        raise ToolError(f"{field} must be HH:MM, got {value!r}")


def _check_days(days, field) -> list:
    if not isinstance(days, list) or any(d not in DAYS for d in days):
        raise ToolError(f"{field} must be a list of: {', '.join(DAYS)}")
    return days


def _find_item(memory, ref) -> dict:
    """מאתר פריט לפי מזהה או לפי חלק מהשם ('אלגברה' -> 'אלגברה לינארית')."""
    items = memory["items"]
    if str(ref).isdigit():
        for it in items:
            if it["id"] == int(ref):
                return it
    ref_l = str(ref).strip().lower()
    matches = [it for it in items if ref_l in it["title"].lower() or it["title"].lower() in ref_l]
    if len(matches) == 1:
        return matches[0]
    titles = ", ".join(f"#{it['id']} {it['title']}" for it in items) or "none"
    reason = "ambiguous" if matches else "not found"
    raise ToolError(f"item {ref!r} {reason}. items: {titles}")


# ---------- הכלים ----------

def add_study_item(memory, title, hours, due_date=None):
    if not str(title).strip():
        raise ToolError("title is empty")
    if not isinstance(hours, (int, float)) or hours <= 0:
        raise ToolError("hours must be a positive number")
    due = due_date or memory["preferences"].get("exam_date")
    if not due:
        raise ToolError("due_date missing and no exam_date saved")
    _parse_date(due, "due_date")
    item_id = max((it["id"] for it in memory["items"]), default=0) + 1
    memory["items"].append({"id": item_id, "title": title.strip(), "due_date": due,
                            "hours": hours, "done_hours": 0, "status": "open"})
    return f"added #{item_id} {title} due {due} {hours}h"


def build_weekly_schedule(memory, week_start=None):
    prefs = memory["preferences"]
    if not prefs.get("start_time") or not prefs.get("end_time"):
        raise ToolError("no study hours saved; ask the user and call update_memory first")
    open_items = sorted([it for it in memory["items"] if it["status"] == "open"],
                        key=lambda it: it["due_date"])
    if not open_items:
        raise ToolError("no open study items; add some with add_study_item")

    start = _parse_date(week_start, "week_start") if week_start else today()
    t0, t1 = _parse_time(prefs["start_time"], "start_time"), _parse_time(prefs["end_time"], "end_time")
    session = timedelta(minutes=prefs.get("session_minutes", 60))
    blocked = set(prefs.get("blocked_days", []))
    allowed = set(prefs.get("study_days") or DAYS) - blocked
    remaining = {it["id"]: it["hours"] - it["done_hours"] for it in open_items}

    schedule, turn = [], 0
    for offset in range(7):
        day = start + timedelta(days=offset)
        day_name = DAYS[day.weekday()]
        if day_name not in allowed:
            continue
        slot = t0
        while slot + session <= t1:
            # תור מעגלי בין הפריטים שעוד נשארו להם שעות ושלא עבר תאריך היעד שלהם
            candidates = [it for it in open_items
                          if remaining[it["id"]] > 0 and it["due_date"] >= day.isoformat()]
            if not candidates:
                break
            it = candidates[turn % len(candidates)]
            turn += 1
            remaining[it["id"]] -= session.total_seconds() / 3600
            schedule.append({"date": day.isoformat(), "day": day_name,
                             "start": slot.strftime("%H:%M"), "end": (slot + session).strftime("%H:%M"),
                             "item_id": it["id"], "topic": it["title"]})
            slot += session
    memory["schedule"] = schedule
    if not schedule:
        return "no free slots this week under current preferences"
    return "\n".join(f"{s['day'][:3]} {s['date']} {s['start']}-{s['end']} {s['topic']}" for s in schedule)


def search_resources(memory, query, limit=3):
    """כלי חיצוני: חיפוש בוויקיפדיה (עברית אם יש אותיות עבריות, אחרת אנגלית)."""
    if not str(query).strip():
        raise ToolError("query is empty")
    lang = "he" if any("֐" <= ch <= "׿" for ch in query) else "en"
    params = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": query,
                                     "srlimit": max(1, min(int(limit), 5)), "format": "json"})
    req = urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?{params}",
                                 headers={"User-Agent": "StudyPlannerExercise/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            hits = json.load(resp)["query"]["search"]
    except Exception as e:  # רשת/שרת - מחזירים למודל כשגיאה ולא מפילים את הסוכן
        raise ToolError(f"search failed: {e}")
    if not hits:
        return f"no results for {query!r}"
    base = f"https://{lang}.wikipedia.org/wiki/"
    return "\n".join(f"{h['title']} - {base}{urllib.parse.quote(h['title'].replace(' ', '_'))}" for h in hits)


def log_progress(memory, item, hours, date=None):
    if not isinstance(hours, (int, float)) or hours <= 0:
        raise ToolError("hours must be a positive number")
    it = _find_item(memory, item)
    when = _parse_date(date, "date").isoformat() if date else today().isoformat()
    it["done_hours"] += hours
    if it["done_hours"] >= it["hours"]:
        it["status"] = "done"
    memory["progress"].append({"date": when, "item_id": it["id"], "topic": it["title"], "hours": hours})
    return f"logged {hours}h {it['title']} ({it['done_hours']}/{it['hours']}h, {it['status']})"


def update_memory(memory, preferences=None, decision=None):
    if not preferences and not decision:
        raise ToolError("nothing to update: pass preferences and/or decision")
    out = []
    if preferences:
        unknown = set(preferences) - PREF_KEYS
        if unknown:
            raise ToolError(f"unknown preference keys {sorted(unknown)}; allowed: {sorted(PREF_KEYS)}")
        for key in ("study_days", "blocked_days"):
            if key in preferences:
                _check_days(preferences[key], key)
        for key in ("start_time", "end_time"):
            if key in preferences:
                _parse_time(preferences[key], key)
        if "exam_date" in preferences:
            _parse_date(preferences["exam_date"], "exam_date")
        memory["preferences"].update(preferences)
        out.append("prefs saved: " + ", ".join(sorted(preferences)))
    if decision:
        memory["decisions"].append(str(decision))
        out.append("decision saved")
    return "; ".join(out)


def get_memory(memory, section):
    if section not in memory:
        raise ToolError(f"unknown section {section!r}; use one of {sorted(memory)}")
    return json.dumps(memory[section], ensure_ascii=False, separators=(",", ":"))


# ---------- הגדרות הכלים (JSON Schema) - אותו מקור לשתי הגרסאות ----------

_DAYS_SCHEMA = {"type": "array", "items": {"type": "string", "enum": DAYS}}

TOOL_SPECS = [
    {"name": "add_study_item",
     "description": "Add a study topic/task with a due date and estimated hours.",
     "input_schema": {"type": "object", "properties": {
         "title": {"type": "string"},
         "hours": {"type": "number", "description": "Estimated hours needed"},
         "due_date": {"type": "string", "description": "YYYY-MM-DD; defaults to the saved exam_date"}},
         "required": ["title", "hours"]}},
    {"name": "build_weekly_schedule",
     "description": "Build a 7-day schedule from saved preferences and open items. Saves it to memory.",
     "input_schema": {"type": "object", "properties": {
         "week_start": {"type": "string", "description": "YYYY-MM-DD; defaults to today"}}}},
    {"name": "search_resources",
     "description": "Search Wikipedia for study material on a topic. Returns titles and links.",
     "input_schema": {"type": "object", "properties": {
         "query": {"type": "string"},
         "limit": {"type": "integer", "description": "1-5, default 3"}},
         "required": ["query"]}},
    {"name": "log_progress",
     "description": "Record hours actually studied for an item (by id or part of its title).",
     "input_schema": {"type": "object", "properties": {
         "item": {"type": "string", "description": "Item id or title"},
         "hours": {"type": "number"},
         "date": {"type": "string", "description": "YYYY-MM-DD; defaults to today"}},
         "required": ["item", "hours"]}},
    {"name": "update_memory",
     "description": "Save lasting user preferences and/or a planning decision to long-term memory. "
                    "Only for things the user explicitly stated or confirmed.",
     "input_schema": {"type": "object", "properties": {
         "preferences": {"type": "object", "description": "Any subset of these keys", "properties": {
             "study_days": _DAYS_SCHEMA,
             "blocked_days": _DAYS_SCHEMA,
             "start_time": {"type": "string", "description": "HH:MM"},
             "end_time": {"type": "string", "description": "HH:MM"},
             "session_minutes": {"type": "integer"},
             "exam_date": {"type": "string", "description": "YYYY-MM-DD"}}},
         "decision": {"type": "string", "description": "A short planning decision, e.g. topic order"}}}},
    {"name": "get_memory",
     "description": "Read a full memory section that is not in the context "
                    "(preferences, decisions, items, progress, schedule).",
     "input_schema": {"type": "object", "properties": {
         "section": {"type": "string", "enum": ["preferences", "decisions", "items", "progress", "schedule"]}},
         "required": ["section"]}},
]

FUNCTIONS = {
    "add_study_item": add_study_item,
    "build_weekly_schedule": build_weekly_schedule,
    "search_resources": search_resources,
    "log_progress": log_progress,
    "update_memory": update_memory,
    "get_memory": get_memory,
}


def run_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """מריץ כלי אחד מול הזיכרון שעל הדיסק. מחזיר (פלט, is_error).

    טוען -> מריץ -> שומר. כך כל שינוי נשמר מיד, ושתי הגרסאות מתנהגות אותו דבר.
    """
    fn = FUNCTIONS.get(name)
    if fn is None:
        return f"unknown tool {name!r}", True
    memory = memory_store.load()
    try:
        result = fn(memory, **(tool_input or {}))
    except ToolError as e:
        return str(e), True
    except TypeError as e:  # פרמטר חסר/מיותר
        return f"bad arguments: {e}", True
    memory_store.save(memory)
    return result, False
