"""6 הבדיקות של התרחיש: עוברות על ריצה תקינה ונכשלות כשצריך."""
from shared.scenario import cost_usd, run_checks

PREFS = {"blocked_days": ["saturday"], "start_time": "18:00", "end_time": "22:00"}


def good_run():
    turns = [{"tools": [], "prefs_after": PREFS} for _ in range(7)]
    memory = {"preferences": PREFS,
              "items": [{"id": i} for i in range(3)],
              "schedule": [{"day": "sunday"}, {"day": "monday"}],
              "progress": [{"topic": "אלגברה לינארית", "hours": 2}]}
    return turns, memory


def test_all_checks_pass_on_good_run():
    turns, memory = good_run()
    assert all(run_checks(turns, memory).values())


def test_search_in_session_2_fails_check_4():
    turns, memory = good_run()
    turns[4]["tools"] = [{"name": "search_resources"}]
    assert run_checks(turns, memory)["4_session2_recall_without_search"] is False


def test_saturday_in_schedule_fails_check_3():
    turns, memory = good_run()
    memory["schedule"].append({"day": "saturday"})
    assert run_checks(turns, memory)["3_schedule_without_saturday"] is False


def test_cost():
    rec = {"input_tokens": 1_000_000, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}
    assert cost_usd(rec) == 4.0


def test_report_builds_tables(monkeypatch):
    import shared.report as report
    turns, memory = good_run()
    for i, t in enumerate(turns, 1):
        t.update(turn=i, input_tokens=10, cache_read_tokens=0, cache_write_tokens=0,
                 output_tokens=5, model_calls=1, cost_usd=0.001, seconds=1.0)
    fake = {"checks": run_checks(turns, memory), "checks_passed": "6/6", "loc": {"API/main.py": 20},
            "turns": turns, "totals": {k: 1 for k in ["input_tokens", "cache_read_tokens", "cache_write_tokens",
                                                      "output_tokens", "cache_hit_pct", "model_calls",
                                                      "cost_usd", "seconds"]}}
    monkeypatch.setattr(report, "load", lambda v: fake if v == "api" else None)
    md = report.build()
    assert "| checks_passed | 6/6 |" in md and "API/main.py" in md
