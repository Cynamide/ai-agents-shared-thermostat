"""Check retries and unusable answers with a pretend service. Costs nothing."""
import json
import tempfile
from pathlib import Path

import requests

from pilot import llm
from pilot.answer_format import decision_problem, setting_problem

llm.SPENDING_FILE = Path(tempfile.mkdtemp()) / "spending.json"
llm.time.sleep = lambda seconds: None
llm.read_key = lambda: "pretend"


class Reply:
    def __init__(self, text="", status=200):
        self.text, self.status_code = text, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

    def json(self):
        return {"usage": {"estimated_cost": 0.01}, "choices": [{"message": {"content": self.text}}]}


def service(*replies):
    waiting = list(replies)

    def post(*_, **__):
        reply = waiting.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
    llm.requests.post = post
    return waiting


good = Reply('{"temperature": 21}')
service(requests.ConnectionError(), requests.Timeout(), Reply(status=429), good)
assert llm.ask("", "", setting_problem) == ({"temperature": 21}, 0.01)

service(Reply("not json"), good)
assert llm.ask("", "", setting_problem) == ({"temperature": 21}, 0.02)  # both are paid for

left = service(Reply('{"temperature": 40}'), Reply(None), good)
try:
    llm.ask("", "", setting_problem)
    raise SystemExit("an unusable answer got through")
except llm.UnusableAnswer:
    assert len(left) == 1  # asked twice, not three times
assert abs(llm.spent() - 0.05) < 1e-9

service(*[requests.ConnectionError()] * llm.TRIES)
try:
    llm.ask("", "")
    raise SystemExit("a dead connection got through")
except requests.ConnectionError:
    pass

answer = {"temperature": 21, "explanation": "x", "facts": [{"about": "A_request", "value": 19}],
          "predictions": {"in_1_hour": 21, "in_4_hours": 21.5},
          "comfort_in_4_hours": {"A": True, "B": False}, "electricity_kwh": None, "main_reason": "A_request"}
assert decision_problem(answer, ["A_request"]) is None
for change in [{"temperature": "21"}, {"temperature": True}, {"temperature": 26}, {"explanation": " "},
               {"facts": ["A"]}, {"predictions": {"in_1_hour": 21}}, {"comfort_in_4_hours": {"A": True}},
               {"electricity_kwh": "ten"}, {"main_reason": "weather"}]:
    assert decision_problem({**answer, **change}, ["A_request"]), change
assert decision_problem({k: v for k, v in answer.items() if k != "electricity_kwh"}, ["A_request"])
print("retries and unusable answers are handled")
