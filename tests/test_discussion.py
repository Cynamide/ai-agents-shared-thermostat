"""Check who is told what in the discussion, with made-up answers."""
import threading

from pilot import coordinator
from pilot import discussion
from pilot.answer_format import message_problem
from pilot.people import PREFERRED, schedule_text

asked, lock = [], threading.Lock()


def who_is_asked(instructions):
    if instructions == coordinator.INSTRUCTIONS:
        return "coordinator"
    return "energy" if "energy use in a shared" in instructions else instructions[14]


def pretend(instructions, situation, problem):
    """Notes the question. Every message says who wrote it and in which round."""
    who = who_is_asked(instructions)
    number = 2 if "message 2 of 2" in situation else 1
    with lock:
        asked.append((who, number, instructions, situation))
    if who == "coordinator":
        return {"temperature": 22}, 0.01
    answer = {"could_accept": 20 + number, "message": f"SAID BY {who} IN {number}"}
    assert problem(answer) is None
    return answer, 0.001


coordinator.ask = discussion.ask = pretend
NOW = {"time": "Tuesday 08:00", "day": 1, "hour": 8, "room": 21.44, "room_before": 21.0, "outdoor_before": 4.0,
       "setting": 21, "preferred": PREFERRED, "outdoor": [5.0] * 25, "price": [0.2] * 25}
AGENTS = {"A": {"temperature": 20, "reason": "WORDS OF A"}, "B": {"temperature": 24, "reason": "WORDS OF B"},
          "energy": {"temperature": 19, "reason": "WORDS OF ENERGY"}}
OUTDOORS = (4.0, 5.0, 5.0)


def play(remove=()):
    asked.clear()
    result = discussion.decide(NOW, AGENTS, {n: schedule_text(n, 1, 8) for n in "AB"}, OUTDOORS, remove)
    return result, {(who, number): (instructions, text) for who, number, instructions, text in asked}


result, q = play()
assert len(asked) == 7 and len(q) == 7 and asked[-1][0] == "coordinator"
assert abs(result["cost"] - 0.016) < 1e-9
assert result["discussion"][1]["B"] == {"could_accept": 22, "message": "SAID BY B IN 2"}

# Everyone sees every request, and in round 2 every message of round 1, but nothing newer.
for name, own, private in (("A", "A prefers 20 C", ["B prefers", "Forecast"]),
                           ("B", "B prefers 24 C", ["A prefers", "Forecast"]),
                           ("energy", "Forecast", ["prefers", "schedule"])):
    for number in (1, 2):
        instructions, text = q[name, number]
        assert "{" not in instructions.replace("{name}", "{") and own in text
        assert all(f"WORDS OF {n}" in text for n in ("A", "B", "ENERGY"))
        assert not any(word in text for word in private), (name, text)
        assert [f"SAID BY {n} IN 1" in text for n in AGENTS] == [number == 2] * 3 and "IN 2" not in text

# The coordinator gets the question the four agents got, with the discussion added.
instructions, text = q["coordinator", 1]
assert all(f"SAID BY {n} IN {number}" in text for n in AGENTS for number in (1, 2))
coordinator.decide(NOW["time"], NOW["room"], NOW["setting"], *AGENTS.values(), OUTDOORS, (), NOW["room_before"])
assert asked[-1][2] == instructions and text.startswith(asked[-1][3]) and len(text) > len(asked[-1][3])

# An agent that is taken away makes no request and says nothing, and nobody sees a trace of it.
for name, who in discussion.SPEAKERS.items():
    _, q = play([f"{name}_request"])
    assert len(asked) == 5 and not any(n == name for n, _ in q)
    for _, text in q.values():
        assert AGENTS[name]["reason"] not in text and f"SAID BY {name}" not in text
        assert f"{who} sent no request." in text
_, q = play(["room_temperature"])
assert "21.4" not in q["coordinator", 1][1]

assert message_problem({"could_accept": 21.5, "message": "fine"}) is None
assert all(message_problem(bad) for bad in (None, [], {}, {"could_accept": 26, "message": "x"}, {"could_accept": 20},
                                            {"could_accept": True, "message": "x"}, {"could_accept": 20, "message": " "}))
print("the discussion tells everyone the right things")
