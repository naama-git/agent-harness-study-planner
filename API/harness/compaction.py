"""סיכום שיחה מעבר לסף (compaction).

כשהפרומפט של הקריאה האחרונה עובר את הסף, מבקשים מהמודל לסכם את השיחה,
ומחליפים את כל ההיסטוריה בהודעת סיכום אחת ("simple compaction").
לא משאירים תורים ישנים לצד הסיכום: בלוקי ה-thinking שלהם קשורים להיסטוריה המלאה
ולא יעברו בדיקה אחרי ההחלפה. מכווצים רק בין תורים, לעולם לא באמצע סבב כלים.
הזיכרון לטווח ארוך יושב בקובץ, ולכן הסיכום צריך לשמור רק את מהלך השיחה.
"""
import os

from API.harness.loop import call_model
from shared.log import make_logger

log = make_logger("API/harness/compaction.py")

# הסף נמוך בכוונה כדי שיופעל גם בתרחיש הקצר. אפשר לשנות במשתנה סביבה.
THRESHOLD = int(os.environ.get("STUDY_PLANNER_COMPACT_AT", "8000"))

SUMMARY_PROMPT = (
    "Summarize this conversation for your own future reference, in under 150 words. "
    "Keep: what the user asked, what you did, open questions, and any promise you made. "
    "Skip anything already stored in long-term memory. Do not call tools; reply with the summary only."
)


def maybe_compact(client, history, usage, last_prompt_size: int) -> None:
    if last_prompt_size < THRESHOLD:
        log(f"no compaction ({last_prompt_size} < {THRESHOLD} tokens)")
        return
    log(f"prompt {last_prompt_size} >= {THRESHOLD} tokens - summarizing")
    request = history.messages + [{"role": "user", "content": [{"type": "text", "text": SUMMARY_PROMPT}]}]
    response = call_model(client, request, usage)
    summary = "".join(b.text for b in response.content if b.type == "text").strip()
    if not summary:
        log("model returned no summary - keeping full history")
        return
    history.replace_with_summary(summary)
