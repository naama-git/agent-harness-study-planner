"""כלים משותפים לבדיקות: לקוח מזויף במקום ה-API, וזיכרון בתיקייה זמנית.

שום בדיקה לא פונה לרשת ולא עולה כסף.
"""
from types import SimpleNamespace as NS

import pytest

import shared.log


@pytest.fixture(autouse=True)
def clean_env(tmp_path, monkeypatch):
    # כל בדיקה מקבלת קובץ זיכרון ריק משלה ותאריך קבוע
    monkeypatch.setenv("STUDY_PLANNER_MEMORY", str(tmp_path / "memory.json"))
    monkeypatch.setenv("STUDY_PLANNER_TODAY", "2026-12-07")  # יום שני
    shared.log.QUIET = True


def usage(inp=100, out=20, read=0, write=0):
    return NS(input_tokens=inp, output_tokens=out,
              cache_read_input_tokens=read, cache_creation_input_tokens=write)


def text(t):
    return NS(type="text", text=t)


def tool_use(name, inp, id="tu_1"):
    return NS(type="tool_use", name=name, input=inp, id=id)


def response(blocks, stop_reason="end_turn", u=None):
    return NS(content=blocks, stop_reason=stop_reason, usage=u or usage())


class FakeClient:
    """מחקה את client.beta.messages.create: מחזיר תשובות מוכנות לפי הסדר ושומר כל בקשה."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kwargs):
        # עותק של הרשימה: ההיסטוריה ממשיכה לגדול אחרי הקריאה
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)
