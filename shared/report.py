"""בונה את REPORT.md מתוך results/api.json ו-results/sdk.json.

  python -m shared.report

החלק המספרי נכתב אוטומטית. את החלק האיכותני (מה הרגשתי, מה הפתיע) כותבים ביד בסוף.
"""
import json

from shared.log import make_logger
from shared.scenario import ROOT

log = make_logger("shared/report.py")


def load(version):
    path = ROOT / "results" / f"{version}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def build() -> str:
    runs = {v: r for v in ("api", "sdk") if (r := load(v))}
    if not runs:
        return "# REPORT\n\nאין עדיין תוצאות. הריצו `python -m API.main` ו-`python -m SDK.main`.\n"
    names = list(runs)
    out = ["# REPORT - API מול SDK", ""]

    out += ["## סיכום", ""]
    keys = ["checks_passed", "input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens",
            "cache_hit_pct", "model_calls", "cost_usd", "seconds", "loc_total"]
    def val(r, k):
        if k == "checks_passed":
            return r["checks_passed"]
        if k == "loc_total":
            return sum(r["loc"].values())
        return r["totals"][k]
    out += [table(["מדד", *names], [[k, *(val(runs[n], k) for n in names)] for k in keys]), ""]

    out += ["## בדיקות", ""]
    check_names = next(iter(runs.values()))["checks"]
    out += [table(["בדיקה", *names], [[c, *("✅" if runs[n]["checks"][c] else "❌" for n in names)]
                                      for c in check_names]), ""]

    for n in names:
        out += [f"## תורים - {n}", ""]
        rows = [[t["turn"], t["input_tokens"], t["cache_read_tokens"], t["cache_write_tokens"],
                 t["output_tokens"], t["model_calls"], ", ".join(x["name"] for x in t["tools"]) or "-",
                 t["cost_usd"], t["seconds"]] for t in runs[n]["turns"]]
        out += [table(["תור", "in", "cache read", "cache write", "out", "calls", "tools", "$", "sec"], rows), ""]

    out += ["## שורות קוד לפי קובץ", ""]
    for n in names:
        out += [f"**{n}**", "", table(["קובץ", "שורות"], sorted(runs[n]["loc"].items())), ""]

    out += ["## הערות איכותניות", "",
            "- מה היה קל / קשה בכל גרסה:",
            "- איפה ה-SDK חסך קוד, ואיפה איבדתי שליטה:",
            "- הבדלים בהתנהגות המודל בין הגרסאות:",
            "- מה הייתי בוחר לפרויקט אמיתי ולמה:", ""]
    return "\n".join(out)


if __name__ == "__main__":
    (ROOT / "REPORT.md").write_text(build(), encoding="utf-8")
    log("wrote REPORT.md")
