"""הרצת כלים: לוקח בלוקי tool_use מהתשובה ומחזיר בלוקי tool_result.

שגיאה לא מפילה את הסוכן - היא חוזרת למודל עם is_error=True כדי שיתקן.
"""
from shared.log import make_logger
from shared.tools import TOOL_SPECS, run_tool

log = make_logger("API/harness/tools.py")

DEFINITIONS = TOOL_SPECS  # רשימה קבועה וממוינת - שינוי בה באמצע סשן שובר את ה-cache


def execute(tool_uses: list, called: list) -> list:
    results = []
    for block in tool_uses:
        output, is_error = run_tool(block.name, block.input)
        log(f"{block.name}({block.input}) -> {'ERROR: ' if is_error else ''}{output}")
        called.append({"name": block.name, "input": block.input, "is_error": is_error})
        result = {"type": "tool_result", "tool_use_id": block.id, "content": output}
        if is_error:
            result["is_error"] = True
        results.append(result)
    return results
