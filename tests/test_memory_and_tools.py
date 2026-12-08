"""זיכרון וכלים משותפים: שמירה וטעינה, לו"ז בלי שבת, התקדמות, הקשר."""
from shared import memory_store
from shared.context import render_context
from shared.tools import run_tool


def setup_prefs():
    run_tool("update_memory", {"preferences": {
        "start_time": "18:00", "end_time": "22:00", "session_minutes": 90,
        "blocked_days": ["saturday"], "exam_date": "2027-01-03"}})


def test_memory_save_and_load_roundtrip():
    mem = memory_store.empty_memory()
    mem["preferences"]["blocked_days"] = ["saturday"]
    memory_store.save(mem)
    assert memory_store.load() == mem


def test_load_without_file_gives_empty_memory():
    assert memory_store.load() == memory_store.empty_memory()


def test_add_item_defaults_to_exam_date():
    setup_prefs()
    out, err = run_tool("add_study_item", {"title": "אלגברה לינארית", "hours": 10})
    assert not err and out.startswith("added #1")
    assert memory_store.load()["items"][0]["due_date"] == "2027-01-03"


def test_schedule_skips_saturday():
    setup_prefs()
    run_tool("add_study_item", {"title": "אלגברה", "hours": 10})
    run_tool("add_study_item", {"title": "חדו\"א", "hours": 10})
    out, err = run_tool("build_weekly_schedule", {})
    assert not err
    sched = memory_store.load()["schedule"]
    assert sched and all(s["day"] != "saturday" for s in sched)
    assert {s["start"] for s in sched} == {"18:00", "19:30"}  # שני מפגשים של 90 דקות בערב


def test_log_progress_by_partial_name():
    setup_prefs()
    run_tool("add_study_item", {"title": "אלגברה לינארית", "hours": 10})
    out, err = run_tool("log_progress", {"item": "אלגברה", "hours": 2})
    assert not err
    mem = memory_store.load()
    assert mem["items"][0]["done_hours"] == 2
    assert mem["progress"][0]["hours"] == 2


def test_invalid_preference_is_error_and_not_saved():
    out, err = run_tool("update_memory", {"preferences": {"blocked_days": ["shabbat"]}})
    assert err
    assert memory_store.load()["preferences"] == {}


def test_context_has_prefs_items_and_last_3_decisions():
    setup_prefs()
    run_tool("add_study_item", {"title": "אלגברה", "hours": 4})
    for i in range(5):
        run_tool("update_memory", {"decision": f"d{i}"})
    ctx = render_context(memory_store.load())
    assert ctx.startswith("<memory>") and "saturday" in ctx and "אלגברה" in ctx
    assert "d4" in ctx and "d2" in ctx and "d1" not in ctx


def test_search_failure_is_error(monkeypatch):
    import urllib.request

    def boom(*a, **k):
        raise OSError("offline")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    out, err = run_tool("search_resources", {"query": "linear algebra"})
    assert err and "search failed" in out
