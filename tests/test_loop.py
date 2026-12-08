"""הלולאה: עוצרת ב-end_turn, מריצה כלים עם הפרמטרים הנכונים, ומחזירה is_error בשגיאה."""
from conftest import FakeClient, response, text, tool_use, usage

from API.agent import Agent
from shared import memory_store


def test_stops_on_end_turn():
    client = FakeClient([response([text("שלום")])])
    out = Agent(client).send("היי")
    assert out["reply"] == "שלום"
    assert out["model_calls"] == 1
    assert out["tools"] == []


def test_tool_call_gets_right_params_and_result_goes_back():
    prefs = {"start_time": "18:00", "end_time": "22:00", "blocked_days": ["saturday"]}
    client = FakeClient([
        response([tool_use("update_memory", {"preferences": prefs})], "tool_use"),
        response([text("שמרתי")]),
    ])
    out = Agent(client).send("ערבים, לא בשבת")

    assert out["reply"] == "שמרתי"
    assert out["tools"] == [{"name": "update_memory", "input": {"preferences": prefs}, "is_error": False}]
    assert memory_store.load()["preferences"] == prefs
    # הבקשה השנייה מכילה את tool_result עם אותו מזהה, בהודעת user אחת
    last_msg = client.requests[1]["messages"][-1]
    assert last_msg["role"] == "user"
    assert last_msg["content"][0]["tool_use_id"] == "tu_1"
    assert "is_error" not in last_msg["content"][0]


def test_tool_error_returns_is_error():
    client = FakeClient([
        response([tool_use("log_progress", {"item": "אלגברה", "hours": 2})], "tool_use"),
        response([text("לא מצאתי את הנושא")]),
    ])
    out = Agent(client).send("למדתי שעתיים אלגברה")
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["is_error"] is True
    assert "not found" in result["content"]
    assert out["tools"][0]["is_error"] is True


def test_unknown_tool_and_bad_args_are_errors_not_crashes():
    client = FakeClient([
        response([tool_use("no_such_tool", {}, id="a"),
                  tool_use("add_study_item", {"title": "x"}, id="b")], "tool_use"),
        response([text("ok")]),
    ])
    Agent(client).send("x")
    results = client.requests[1]["messages"][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["a", "b"]  # שתי התוצאות באותה הודעה
    assert all(r["is_error"] for r in results)


def test_history_is_append_only_and_assistant_content_kept_as_is():
    blocks = [text("א")]
    client = FakeClient([response(blocks), response([text("ב")])])
    agent = Agent(client)
    agent.send("1")
    agent.send("2")
    second = client.requests[1]["messages"]
    assert second[1]["content"] is blocks  # אותו אובייקט בדיוק - לא נבנה מחדש
    assert len(second) == 3


def test_cache_marker_on_copy_only():
    client = FakeClient([response([text("ok")])])
    agent = Agent(client)
    agent.send("hi")
    sent = client.requests[0]
    assert sent["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert sent["messages"][-1]["content"][-1]["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" not in agent.history.messages[0]["content"][-1]


def test_request_uses_model_and_effort():
    client = FakeClient([response([text("ok")])])
    Agent(client).send("hi")
    req = client.requests[0]
    assert req["model"] == "claude-opus-5-5"
    assert req["output_config"] == {"effort": "medium"}
    assert "thinking" not in req


def test_compaction_replaces_history_with_summary(monkeypatch):
    from API.harness import compaction
    monkeypatch.setattr(compaction, "THRESHOLD", 1000)
    client = FakeClient([
        response([text("א")], u=usage(inp=1500)),
        response([text("סיכום קצר")]),   # קריאת הסיכום
        response([text("ב")]),
    ])
    agent = Agent(client)
    agent.send("1")
    agent.send("2")
    msgs = agent.history.messages
    assert "<conversation_summary>" in msgs[0]["content"][0]["text"]
    assert len(msgs) == 3  # סיכום + user חדש + assistant
