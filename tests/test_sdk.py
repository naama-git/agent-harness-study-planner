"""גרסת ה-SDK, בלי רשת: עטיפת הכלים והגדרות הסוכן."""
import asyncio

from SDK import tools
from SDK.agent import make_options
from shared import memory_store


def call(name, args):
    t = next(t for t in tools.TOOLS if t.name == name)
    return asyncio.run(t.handler(args))


def test_all_shared_tools_exposed_with_mcp_names():
    assert len(tools.TOOLS) == 6
    assert "mcp__planner__log_progress" in tools.ALLOWED


def test_wrapper_runs_shared_tool_and_records_call():
    tools.called.clear()
    out = call("update_memory", {"preferences": {"blocked_days": ["saturday"]}})
    assert out["is_error"] is False
    assert memory_store.load()["preferences"]["blocked_days"] == ["saturday"]
    assert tools.called == [{"name": "update_memory", "input": {"preferences": {"blocked_days": ["saturday"]}},
                             "is_error": False}]


def test_wrapper_returns_is_error():
    out = call("log_progress", {"item": "אין כזה", "hours": 1})
    assert out["is_error"] is True and "not found" in out["content"][0]["text"]


def test_options_lock_down_the_agent():
    o = make_options()
    assert o.model == "claude-opus-5-5" and o.effort == "medium"
    assert o.tools == [] and o.strict_mcp_config is True and o.setting_sources == []
    assert o.allowed_tools == tools.ALLOWED
