"""הסוכן בגרסת ה-SDK: אותו ממשק כמו API/agent.py (send / close), על Claude Agent SDK.

סשן = חיבור אחד של ClaudeSDKClient. ה-SDK מחזיק את ההיסטוריה, מריץ את הלולאה,
מנהל cache ומסכם שיחה ארוכה. אנחנו מוסיפים רק: הזיכרון מהקובץ ותקציר הקשר בכל תור.
"""
import asyncio

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage

from SDK import tools
from shared import memory_store
from shared.context import SYSTEM_PROMPT, render_context
from shared.log import make_logger

log = make_logger("SDK/agent.py")

MODEL = "claude-opus-5-5"
EFFORT = "medium"


def make_options() -> ClaudeAgentOptions:
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,           # פרומפט משלנו במקום זה של Claude Code
        model=MODEL,
        effort=EFFORT,
        tools=[],                              # בלי כלים מובנים (Bash, Read, ...)
        mcp_servers={tools.SERVER: tools.server},
        allowed_tools=tools.ALLOWED,           # רק הכלים שלנו, בלי שאלות הרשאה
        strict_mcp_config=True,                # מתעלם מקונפיגורציית MCP של המחשב
        setting_sources=[],                    # לא טוען CLAUDE.md / settings מהדיסק
        max_turns=10,                          # replaces: harness/loop.py (MAX_ITERATIONS)
    )


class Agent:
    def __init__(self):
        # לולאת asyncio אחת לכל הסשן, כדי שהממשק יישאר סינכרוני כמו בגרסת ה-API
        self.loop = asyncio.new_event_loop()
        self.client = ClaudeSDKClient(make_options())  # replaces: harness/history.py
        self.loop.run_until_complete(self.client.connect())
        log("new session (SDK client connected)")

    def send(self, text: str) -> dict:
        return self.loop.run_until_complete(self._send(text))

    async def _send(self, text: str) -> dict:
        tools.called.clear()
        mem = memory_store.load()                                  # replaces: harness/memory.py
        prompt = f"{render_context(mem)}\n\n{text}"                # replaces: harness/context.py
        await self.client.query(prompt)
        result = None
        async for msg in self.client.receive_response():          # replaces: harness/loop.py
            if isinstance(msg, ResultMessage):
                result = msg
        u = result.usage or {}                                     # replaces: harness/tokens.py
        rec = {
            "input_tokens": u.get("input_tokens", 0),
            "cache_read_tokens": u.get("cache_read_input_tokens", 0),   # caching אוטומטי - replaces: harness/caching.py
            "cache_write_tokens": u.get("cache_creation_input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0),
            "model_calls": result.num_turns,
            "sdk_cost_usd": result.total_cost_usd,
        }
        log(f"result: {result.subtype}, turns={result.num_turns}, in={rec['input_tokens']} "
            f"cache_read={rec['cache_read_tokens']} out={rec['output_tokens']}")
        # compaction אוטומטי בתוך Claude Code - replaces: harness/compaction.py
        return {**rec, "tools": list(tools.called), "reply": (result.result or "").strip()}

    def close(self) -> None:
        self.loop.run_until_complete(self.client.disconnect())
        self.loop.close()
        log("session closed")
