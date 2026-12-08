"""קובץ הזיכרון: JSON אחד על הדיסק, משותף לשתי הגרסאות.

כל סשן חדש טוען אותו מחדש, וכל כלי שמשנה משהו שומר אותו מיד.
כך "זיכרון" הוא פשוט קובץ שאפשר לפתוח ולקרוא - בלי קסם.
"""
import json
import os
from pathlib import Path

# אפשר להחליף את הנתיב במשתנה סביבה (הבדיקות משתמשות בזה כדי לא לגעת בקובץ האמיתי)
DEFAULT_PATH = Path(__file__).parent / "memory.json"


def memory_path() -> Path:
    return Path(os.environ.get("STUDY_PLANNER_MEMORY", DEFAULT_PATH))


def empty_memory() -> dict:
    return {
        "preferences": {},   # study_days, start_time, end_time, session_minutes, blocked_days, exam_date
        "decisions": [],     # רשימת מחרוזות, החדשה בסוף
        "items": [],         # {id, title, due_date, hours, done_hours, status}
        "progress": [],      # {date, item_id, topic, hours}
        "schedule": [],      # הלו"ז האחרון שנבנה: {date, day, start, end, item_id, topic}
    }


def load() -> dict:
    path = memory_path()
    if not path.exists():
        return empty_memory()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {**empty_memory(), **data}  # משלים מפתחות חסרים


def save(memory: dict) -> None:
    path = memory_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8")


def reset() -> None:
    """מצב נקי: כל ריצת תרחיש מתחילה מזיכרון ריק."""
    save(empty_memory())
