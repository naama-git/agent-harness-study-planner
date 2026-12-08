"""מה נכנס לקונטקסט בכל תור.

בלוק <memory> קטן (shared/context.py) מצורף בתחילת הודעת המשתמש של התור.
הוא נשאר בהיסטוריה ולא נמחק בתור הבא - append-only, כך ש-cache ובלוקי thinking נשמרים.
"""
from shared.context import render_context
from shared.log import make_logger

log = make_logger("API/harness/context.py")


def user_turn(memory: dict, text: str) -> list:
    snapshot = render_context(memory)
    log(f"injected memory snapshot ({len(snapshot)} chars)")
    return [{"type": "text", "text": snapshot}, {"type": "text", "text": text}]
