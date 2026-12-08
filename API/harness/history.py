"""היסטוריית ההודעות של הסשן.

ה-API לא זוכר כלום בין קריאות - שולחים את כל ההיסטוריה בכל פעם.
הכלל החשוב: רק מוסיפים בסוף (append-only). את תשובות המודל שומרים כמו שהן,
כולל בלוקי thinking. עריכה של תור ישן שוברת את ה-cache, ובמודלים החדשים גם
פוסלת את בלוקי ה-thinking שאחריה. החריג היחיד: compaction מחליף הכול בסיכום אחד.
"""
from shared.log import make_logger

log = make_logger("API/harness/history.py")


class History:
    def __init__(self):
        self.messages = []

    def add_user(self, content) -> None:
        self.messages.append({"role": "user", "content": content})
        log(f"+ user ({len(self.messages)} messages)")

    def add_assistant(self, content) -> None:
        # content = response.content כמו שהוא (בלוקי text / thinking / tool_use)
        self.messages.append({"role": "assistant", "content": content})
        types = [b.type for b in content]
        log(f"+ assistant {types} ({len(self.messages)} messages)")

    def add_tool_results(self, results: list) -> None:
        # כל תוצאות הכלים של אותו תור - בהודעת user אחת
        self.messages.append({"role": "user", "content": results})
        log(f"+ {len(results)} tool_result ({len(self.messages)} messages)")

    def replace_with_summary(self, summary: str) -> None:
        before = len(self.messages)
        self.messages = [{"role": "user", "content": [
            {"type": "text", "text": f"<conversation_summary>\n{summary}\n</conversation_summary>"}]}]
        log(f"compacted {before} messages -> 1 summary message")
