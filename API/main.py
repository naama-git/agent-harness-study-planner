"""נקודת כניסה לגרסת ה-API.

  python -m API.main          מריץ את scenario.json ושומר results/api.json
  python -m API.main --chat   שיחה חופשית (הזיכרון נשמר בין הרצות)
"""
import os
import sys
from pathlib import Path

from API.agent import Agent
from shared.scenario import run_scenario

HERE = Path(__file__).parent
LOC_FILES = sorted([HERE / "main.py", HERE / "agent.py", *(HERE / "harness").glob("*.py")])


def chat() -> None:
    agent = Agent()
    print("כתבי הודעה (שורה ריקה ליציאה)")
    while text := input("> ").strip():
        print(agent.send(text)["reply"])
    agent.close()


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set. Set it as an environment variable (never in code).")
    if "--chat" in sys.argv:
        chat()
    else:
        run_scenario(Agent, "api", LOC_FILES)
