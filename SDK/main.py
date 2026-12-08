"""נקודת כניסה לגרסת ה-SDK.

  python -m SDK.main          מריץ את scenario.json ושומר results/sdk.json
  python -m SDK.main --chat   שיחה חופשית

רץ על החיבור של Claude Code (claude login), בלי ANTHROPIC_API_KEY בסביבה.
"""
import os
import sys
from pathlib import Path

from SDK.agent import Agent
from shared.scenario import run_scenario

HERE = Path(__file__).parent
LOC_FILES = [HERE / "main.py", HERE / "agent.py", HERE / "tools.py"]


def chat() -> None:
    agent = Agent()
    print("כתבי הודעה (שורה ריקה ליציאה)")
    while text := input("> ").strip():
        print(agent.send(text)["reply"])
    agent.close()


if __name__ == "__main__":
    if os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is set - the SDK would bill the key instead of the Claude Code login. "
                 "Unset it for this shell and run again.")
    if "--chat" in sys.argv:
        chat()
    else:
        run_scenario(Agent, "sdk", LOC_FILES)
