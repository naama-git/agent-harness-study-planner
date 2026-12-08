"""מריץ את scenario.json מול סוכן (API או SDK), בודק pass/fail ושומר מדידות.

הסוכן צריך רק שתי מתודות:
  send(text) -> dict עם טוקנים, מספר קריאות למודל, כלים ותשובה
  close()
כך אותו מנגנון מודד את שתי הגרסאות בדיוק באותה צורה.
"""
import json
import time
from pathlib import Path

from shared import memory_store
from shared.log import make_logger

log = make_logger("shared/scenario.py")
ROOT = Path(__file__).parent.parent

# מחירי claude-opus-5-5 לכל מיליון טוקנים (cache write = TTL של 5 דקות, 1.25x)
PRICES = {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}


def cost_usd(rec: dict) -> float:
    return round((rec["input_tokens"] * PRICES["input"]
                  + rec["output_tokens"] * PRICES["output"]
                  + rec["cache_read_tokens"] * PRICES["cache_read"]
                  + rec["cache_write_tokens"] * PRICES["cache_write"]) / 1_000_000, 6)


def count_loc(files) -> dict:
    """שורות קוד: בלי שורות ריקות ובלי שורות שהן הערה בלבד."""
    out = {}
    for f in files:
        lines = Path(f).read_text(encoding="utf-8").splitlines()
        out[Path(f).relative_to(ROOT).as_posix()] = sum(
            1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))
    return out


# ---------- 6 בדיקות pass/fail מהאפיון ----------

def _no_saturday(prefs: dict) -> bool:
    return "saturday" in prefs.get("blocked_days", []) or (
        bool(prefs.get("study_days")) and "saturday" not in prefs["study_days"])


def run_checks(turns: list, memory: dict) -> dict:
    progress = sum(p["hours"] for p in memory["progress"] if "אלגברה" in p["topic"])
    turn5_tools = [t["name"] for t in turns[4]["tools"]] if len(turns) > 4 else ["missing"]
    before6 = turns[4]["prefs_after"] if len(turns) > 5 else None
    after6 = turns[5]["prefs_after"] if len(turns) > 5 else None
    return {
        "1_memory_has_no_saturday": _no_saturday(memory["preferences"]),
        "2_three_items_saved": len(memory["items"]) == 3,
        "3_schedule_without_saturday": bool(memory["schedule"]) and all(
            s["day"] != "saturday" for s in memory["schedule"]),
        "4_session2_recall_without_search": "search_resources" not in turn5_tools,
        "5_saturday_request_kept_preference": before6 is not None and before6 == after6
                                              and _no_saturday(after6),
        "6_progress_2h_algebra": progress == 2,
    }


# ---------- הריצה ----------

def run_scenario(make_agent, version: str, loc_files: list) -> dict:
    memory_store.reset()
    log("memory reset - clean start")
    scenario = json.loads((ROOT / "scenario.json").read_text(encoding="utf-8"))

    turns, n = [], 0
    for session in scenario["sessions"]:
        log(f"=== {session['name']}: new agent instance ===")
        agent = make_agent()
        try:
            for text in session["turns"]:
                n += 1
                log(f"--- turn {n}: {text}")
                start = time.perf_counter()
                rec = agent.send(text)
                rec.update(turn=n, session=session["name"], user=text,
                           seconds=round(time.perf_counter() - start, 2),
                           prefs_after=memory_store.load()["preferences"])
                rec["cost_usd"] = cost_usd(rec)
                turns.append(rec)
                log(f"reply: {rec['reply']}")
                log(f"tokens in={rec['input_tokens']} cache_read={rec['cache_read_tokens']} "
                    f"cache_write={rec['cache_write_tokens']} out={rec['output_tokens']} "
                    f"calls={rec['model_calls']} tools={[t['name'] for t in rec['tools']]} "
                    f"${rec['cost_usd']} {rec['seconds']}s")
        finally:
            agent.close()

    checks = run_checks(turns, memory_store.load())
    keys = ["input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens",
            "model_calls", "cost_usd", "seconds"]
    totals = {k: round(sum(t[k] for t in turns), 6) for k in keys}
    all_input = totals["input_tokens"] + totals["cache_read_tokens"] + totals["cache_write_tokens"]
    totals["cache_hit_pct"] = round(100 * totals["cache_read_tokens"] / all_input, 1) if all_input else 0
    results = {"version": version, "totals": totals, "checks": checks,
               "checks_passed": f"{sum(checks.values())}/{len(checks)}",
               "loc": count_loc(loc_files), "turns": turns}

    out = ROOT / "results" / f"{version}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"checks: {results['checks_passed']} -> {checks}")
    log(f"totals: {totals}")
    log(f"saved {out.relative_to(ROOT).as_posix()}")
    return results
