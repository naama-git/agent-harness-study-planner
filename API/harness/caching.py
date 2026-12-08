"""נקודות cache_control.

ה-cache הוא התאמת קידומת: tools -> system -> messages.
שתי נקודות:
  1. על ה-system (מכסה גם את הכלים) - קבוע לכל הסשן.
  2. על הבלוק האחרון בהודעה האחרונה - כך כל ההיסטוריה עד עכשיו נקראת מה-cache בקריאה הבאה.
את ההיסטוריה עצמה לא משנים: מסמנים עותק, כדי שהסימון "יזוז" קדימה בכל קריאה.
הזזת סימון cache_control לא נחשבת עריכת היסטוריה.
"""
from shared.log import make_logger

log = make_logger("API/harness/caching.py")
EPHEMERAL = {"type": "ephemeral"}


def system_blocks(system_prompt: str) -> list:
    return [{"type": "text", "text": system_prompt, "cache_control": EPHEMERAL}]


def mark_last_message(messages: list) -> list:
    """מחזיר עותק של messages עם cache_control על הבלוק האחרון בהודעה האחרונה."""
    if not messages:
        return messages
    last = messages[-1]
    content = last["content"]
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    content = list(content)
    block = content[-1]
    if isinstance(block, dict):  # הודעת משתמש / תוצאות כלים - תמיד dict אצלנו
        content[-1] = {**block, "cache_control": EPHEMERAL}
        log(f"cache point on messages[{len(messages) - 1}] ({block.get('type')})")
    return messages[:-1] + [{**last, "content": content}]
