"""הדפסה אחידה: כל שורה מתחילה בשם הקובץ שביצע את הפעולה.

כך רואים בזמן ריצה בדיוק איזה חלק ב-harness עושה מה.
"""
import sys

# שורות בעברית במסוף של Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

QUIET = False  # הבדיקות משתיקות את ההדפסות


def make_logger(source: str):
    def log(msg: str) -> None:
        if not QUIET:
            print(f"[{source}] {msg}", flush=True)
    return log
