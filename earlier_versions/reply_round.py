"""An earlier version of part two, tried for one day and not used. See discussion.py.

1. The three agents make their requests, as before.
2. The coordinator suggests a setting. This is the same question the four agents
   without replies get, so the suggestion is what they would have decided.
3. Each agent accepts or objects, with a short reason. They do not see each
   other's replies.
4. The coordinator makes the final decision and explains it, in the same fields.
"""
import json
from concurrent.futures import ThreadPoolExecutor

from pilot import coordinator
from pilot.answer_format import reply_problem
from pilot.energy_agent import describe
from pilot.llm import ask
from pilot.person_agent import about_person

ANSWER = """The coordinator then makes the final decision. Use only the information you are given.

Reply in JSON with exactly these two fields:
  "accept": true or false
  "reason": one short sentence saying why
"""

PERSON = """You speak for {name}, who lives in a shared house.
The house has one thermostat, and it is heated through the floor, so the room
takes hours to change temperature. The coordinator chooses a new setting every
4 hours.

You asked for a setting. The coordinator has heard every agent and now suggests one.
Accept the suggestion or object to it, for {name}. Object if the setting is not good
enough for {name}, or if the suggestion says something about {name} that is not true.
""" + ANSWER

ENERGY = """You speak for energy use in a shared house.
The house has one thermostat, and it is heated through the floor by an electric
heat pump, so the room takes hours to change temperature.

You asked for a setting. The coordinator has heard every agent and now suggests one.
Accept the suggestion or object to it, for energy use and cost. Object if the setting
is not good enough for energy use, or if the suggestion says something about energy
use that is not true. The people's agents speak for comfort, so you do not need to.
""" + ANSWER

SITUATION = """{known}

You asked for {asked:g} C.
The coordinator suggests: {suggestion}
"""

FINAL = """
You then suggested this to the three agents:
{suggestion}

{replies}

Now make the final decision. You may keep your suggestion or change it. A and B have
not seen the suggestion or the replies, only what you write now.
"""

SHOWN = ("temperature", "explanation", "predictions", "comfort_in_4_hours", "electricity_kwh")
SPEAKERS = {"A": "A's agent", "B": "B's agent", "energy": "The energy agent"}


def as_text(suggestion):
    """The parts of the coordinator's answer that say something to the others."""
    return json.dumps({field: suggestion[field] for field in SHOWN}, ensure_ascii=False)


def ask_for_reply(name, known, asked, suggestion):
    instructions = ENERGY if name == "energy" else PERSON.format(name=name)
    situation = SITUATION.format(known=known, asked=asked, suggestion=as_text(suggestion))
    return ask(instructions, situation, reply_problem)


def what_they_know(now, schedules):
    """The same information each agent had when it made its request."""
    known = {n: f"Time now: {now['time']}\nRoom temperature now: {now['room']:.1f} C\n"
                + about_person(n, now["preferred"][n], schedules[n]) for n in "AB"}
    known["energy"] = f"Time now: {now['time']}\n\n" + describe(now["hour"], now["room"], now["outdoor"], now["price"])
    return known


def decide(now, agents, schedules, outdoors, remove=()):
    """Steps 2 to 4. `remove` is for the reason check: an agent that is taken away
    makes no request and gives no reply, and the suggestion is made without it."""
    def coordinate(more=""):
        return coordinator.decide(now["time"], now["room"], now["setting"], agents["A"], agents["B"],
                                  agents["energy"], outdoors, remove, now["room_before"], more)[2:]

    suggestion, cost = coordinate()
    known = what_they_know(now, schedules)
    present = [name for name in SPEAKERS if f"{name}_request" not in remove]
    with ThreadPoolExecutor(3) as pool:
        jobs = {name: pool.submit(ask_for_reply, name, known[name], agents[name]["temperature"], suggestion)
                for name in present}
        replies = {name: job.result() for name, job in jobs.items()}
    lines = [f"{who} replies: {json.dumps(replies[name][0], ensure_ascii=False)}" if name in replies
             else f"{who} sent no reply." for name, who in SPEAKERS.items()]
    answer, last_cost = coordinate(FINAL.format(suggestion=as_text(suggestion), replies="\n".join(lines)))
    return {"suggestion": suggestion, "replies": {name: reply for name, (reply, _) in replies.items()},
            "answer": answer, "cost": cost + last_cost + sum(c for _, c in replies.values())}
