"""זיכרון לטווח ארוך: טעינה מהדיסק בתחילת סשן.

הכלים עצמם שומרים לדיסק (shared/tools.py). כאן רק טוענים בכל תור את המצב העדכני,
כדי שהקונטקסט ישקף גם שינויים שכלים עשו בתור הקודם.
"""
from shared import memory_store
from shared.log import make_logger

log = make_logger("API/harness/memory.py")


def load(reason: str) -> dict:
    memory = memory_store.load()
    log(f"loaded {memory_store.memory_path().name} ({reason}): "
        f"{len(memory['preferences'])} prefs, {len(memory['items'])} items, "
        f"{len(memory['decisions'])} decisions, {len(memory['progress'])} progress")
    return memory
