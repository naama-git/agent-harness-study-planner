"""הסוכן בגרסת ה-API: מחבר את כל חלקי ה-harness לתור אחד.

סדר הפעולות בכל תור:
  1. compaction  - אם השיחה גדולה מדי, מסכמים
  2. memory      - טוענים את הזיכרון העדכני מהדיסק
  3. context     - בונים הודעת משתמש עם תקציר הזיכרון
  4. loop        - מודל <-> כלים עד end_turn
  5. tokens      - מחזירים מדידות לתור
"""
import anthropic

from API.harness import compaction, context, loop, memory
from API.harness.history import History
from API.harness.tokens import TurnUsage
from shared.log import make_logger

log = make_logger("API/agent.py")


class Agent:
    def __init__(self, client=None):
        # Anthropic() קורא את ANTHROPIC_API_KEY מהסביבה - המפתח לא נמצא בקוד
        self.client = client or anthropic.Anthropic()
        self.history = History()
        self.last_prompt_size = 0
        memory.load("session start")
        log("new session (empty history)")

    def send(self, text: str) -> dict:
        usage, called = TurnUsage(), []
        compaction.maybe_compact(self.client, self.history, usage, self.last_prompt_size)
        mem = memory.load("turn")
        self.history.add_user(context.user_turn(mem, text))
        reply = loop.run_turn(self.client, self.history, usage, called)
        self.last_prompt_size = usage.last_prompt_size
        return {**usage.as_dict(), "tools": called, "reply": reply}

    def close(self) -> None:
        log("session closed")
