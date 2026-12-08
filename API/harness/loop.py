"""לולאת הסוכן: קריאה למודל -> הרצת כלים -> שוב, עד שהמודל מסיים (end_turn).

זה לב ה-harness. כל השאר (היסטוריה, cache, קונטקסט) הם שירותים שהלולאה משתמשת בהם.
"""
from API.harness import caching, tools
from shared.context import SYSTEM_PROMPT
from shared.log import make_logger

log = make_logger("API/harness/loop.py")

MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TOKENS = 16000
MAX_ITERATIONS = 10  # רשת ביטחון נגד לולאה אינסופית של כלים
# אם המודל מסרב מסיבות בטיחות, ה-API מריץ את אותה בקשה על מודל חלופי בתוך אותה קריאה
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def call_model(client, messages: list, usage):
    """קריאה אחת ל-Messages API. system ו-tools זהים בכל קריאה בסשן (בשביל ה-cache)."""
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=caching.system_blocks(SYSTEM_PROMPT),
        tools=tools.DEFINITIONS,
        messages=caching.mark_last_message(messages),
        output_config={"effort": EFFORT},
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    usage.add(response.usage)
    return response


def run_turn(client, history, usage, called: list) -> str:
    for i in range(1, MAX_ITERATIONS + 1):
        response = call_model(client, history.messages, usage)
        history.add_assistant(response.content)  # כמו שהוא, כולל thinking
        log(f"iteration {i}: stop_reason={response.stop_reason}")

        if response.stop_reason == "tool_use":
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            history.add_tool_results(tools.execute(tool_uses, called))
            continue

        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if response.stop_reason == "refusal":
            return f"[refusal] {text}"
        if response.stop_reason == "max_tokens":
            return f"[cut off at max_tokens] {text}"
        return text  # end_turn
    log(f"stopped after {MAX_ITERATIONS} iterations")
    return "[stopped: too many tool iterations]"
