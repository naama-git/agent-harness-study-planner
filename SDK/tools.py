"""הכלים בגרסת ה-SDK: אותן פונקציות מ-shared/tools.py, עטופות כשרת MCP פנימי.

ה-SDK מריץ את הכלים בעצמו - אין כאן לולאה ואין בניית tool_result ידנית.
"""
from claude_agent_sdk import create_sdk_mcp_server, tool

from shared.log import make_logger
from shared.tools import TOOL_SPECS, run_tool

log = make_logger("SDK/tools.py")

SERVER = "planner"
called = []  # הכלים שהופעלו בתור הנוכחי (agent.py מאפס בתחילת כל תור)


def _wrap(spec):
    @tool(spec["name"], spec["description"], spec["input_schema"])  # replaces: harness/tools.py (DEFINITIONS)
    async def handler(args):
        output, is_error = run_tool(spec["name"], args)  # replaces: harness/tools.py (execute)
        log(f"{spec['name']}({args}) -> {'ERROR: ' if is_error else ''}{output}")
        called.append({"name": spec["name"], "input": args, "is_error": is_error})
        return {"content": [{"type": "text", "text": output}], "is_error": is_error}
    return handler


TOOLS = [_wrap(s) for s in TOOL_SPECS]
server = create_sdk_mcp_server(name=SERVER, version="1.0.0", tools=TOOLS)
# שמות הכלים כפי שהמודל רואה אותם: mcp__planner__add_study_item וכו'
ALLOWED = [f"mcp__{SERVER}__{s['name']}" for s in TOOL_SPECS]
