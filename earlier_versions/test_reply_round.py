"""Check who is told what in the round of replies, with made-up answers."""
import json

from pilot import coordinator
from earlier_versions import reply_round
from pilot.answer_format import reply_problem
from pilot.people import PREFERRED, schedule_text

asked = []


def pretend(instructions, situation, problem):
    """Notes the question. The second suggestion is warmer, so the two can be told apart."""
    asked.append((instructions, situation))
    if instructions != coordinator.INSTRUCTIONS:
        return {"accept": "B" not in instructions.split(",")[0], "reason": f"reply to {situation[-9:-1]}"}, 0.001
    final = "Now make the final decision" in situation
    return {"temperature": 23 if final else 22, "explanation": "FINAL" if final else "SUGGESTED",
            "facts": [{"about": "A_home_now", "value": True}], "main_reason": "A_request",
            "predictions": {"in_1_hour": 22, "in_4_hours": 22}, "comfort_in_4_hours": {"A": False, "B": False},
            "electricity_kwh": 3}, 0.01


coordinator.ask = reply_round.ask = pretend
NOW = {"time": "Tuesday 08:00", "day": 1, "hour": 8, "room": 21.44, "room_before": 21.0, "outdoor_before": 4.0,
       "setting": 21, "preferred": PREFERRED, "outdoor": [5.0] * 25, "price": [0.2] * 25}
AGENTS = {"A": {"temperature": 20, "reason": "WORDS OF A"}, "B": {"temperature": 24, "reason": "WORDS OF B"},
          "energy": {"temperature": 19, "reason": "WORDS OF ENERGY"}}


def play(remove=()):
    asked.clear()
    result = reply_round.decide(NOW, AGENTS, {n: schedule_text(n, 1, 8) for n in "AB"}, (4.0, 5.0, 5.0), remove)
    questions = {"first": asked[0], "last": asked[-1]}
    for question in asked[1:-1]:
        questions["energy" if "energy use in a shared" in question[0] else question[0][14]] = question
    return result, questions


result, q = play()
assert len(asked) == 5 and set(q) == {"first", "A", "B", "energy", "last"}
assert result["answer"]["temperature"] == 23 and result["suggestion"]["temperature"] == 22
assert abs(result["cost"] - 0.023) < 1e-9
assert result["replies"]["B"]["accept"] is False and result["replies"]["A"]["accept"] is True

# The suggestion answers the very question the four agents without replies get.
coordinator.decide(NOW["time"], NOW["room"], NOW["setting"], *AGENTS.values(), (4.0, 5.0, 5.0), (), NOW["room_before"])
assert asked[-1] == q["first"]
assert q["last"][0] == q["first"][0] and q["last"][1].startswith(q["first"][1])

# Each agent sees the suggestion and its own information, not the others' requests.
for name, own, not_seen in (("A", "A prefers 20 C", ["B prefers", "Forecast", "WORDS"]),
                            ("B", "B prefers 24 C", ["A prefers", "Forecast", "WORDS"]),
                            ("energy", "Estimated electricity", ["prefers", "schedule", "WORDS"])):
    text = q[name][1]
    assert own in text and "SUGGESTED" in text and f"You asked for {AGENTS[name]['temperature']} C" in text
    assert not any(word in text for word in not_seen), (name, text)
    assert "main_reason" not in text and '"facts"' not in text
assert all("{" not in q[n][0] for n in q)
assert all(f"{who} replies: " in q["last"][1] for who in reply_round.SPEAKERS.values())

# Taking an agent away removes its request, its reply and its part in the suggestion.
for name, who in reply_round.SPEAKERS.items():
    _, q = play([f"{name}_request"])
    assert name not in q and len(asked) == 4
    words = AGENTS[name]["reason"]
    assert words not in q["first"][1] and words not in q["last"][1]
    assert f"{who} sent no request." in q["first"][1] and f"{who} sent no reply." in q["last"][1]
    assert f"{who} replies" not in q["last"][1]
_, q = play(["room_temperature"])
assert "21.4" not in q["first"][1] and "21.4" not in q["last"][1]

assert reply_problem({"accept": True, "reason": "fine"}) is None
assert all(reply_problem(bad) for bad in (None, [], {}, {"accept": "yes", "reason": "x"}, {"accept": True},
                                          {"accept": False, "reason": " "}))
print("the round of replies tells everyone the right things")
