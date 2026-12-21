"""Part two of PLAN.md: the four agents, with an open discussion.

1. The three agents make their requests, as before. Now everyone sees all of them.
2. Each sends the others a message and says which setting it could accept.
3. Each reads those messages and answers once more.
4. The coordinator reads everything, decides once and explains it. It gets the same
   question as without the discussion, with the discussion added at the end.
"""
import json
from concurrent.futures import ThreadPoolExecutor

from pilot import coordinator
from pilot.answer_format import message_problem
from pilot.energy_agent import describe
from pilot.llm import ask
from pilot.person_agent import about_person

ROUNDS = 2

ANSWER = """Talk to the other agents and answer what they said. Look for a setting that all of you
could accept, but do not give up what matters for {whom}. If you cannot agree, the
coordinator decides after two rounds of messages.
Use only the information you are given. Everything you say must be true.

Reply in JSON with exactly these two fields:
  "could_accept": the thermostat setting you could accept now, a number from 15 to 25
  "message": one or two short sentences to the other agents
"""

PERSON = """You speak for {name}, who lives in a shared house.
The house has one thermostat, and it is heated through the floor, so the room
takes hours to change temperature. A new setting is chosen every 4 hours.

You, the agent of the other person and an agent for energy use have each asked for
a setting for the next 4 hours.
"""

ENERGY = """You speak for energy use in a shared house.
The house has one thermostat, and it is heated through the floor by an electric
heat pump, so the room takes hours to change temperature. A new setting is chosen
every 4 hours.

You and the agents of the two people who live there, A and B, have each asked for a
setting for the next 4 hours. The people's agents speak for comfort, so you do not
need to.
"""

SITUATION = """{known}

What each agent asked for:
{requests}
{messages}
It is your turn to send message {number} of {rounds}.
"""

# Added to the coordinator's question. "A request" could otherwise mean two things.
FOR_COORDINATOR = """
The agents then talked to each other. All of them saw every request and message.
{messages}
In "facts", a request is the temperature the agent first asked for, before they talked.
A and B have not seen the discussion, only what you write now.
"""

SPEAKERS = {"A": "A's agent", "B": "B's agent", "energy": "The energy agent"}


def instructions_for(name):
    if name == "energy":
        return ENERGY + "\n" + ANSWER.format(whom="energy use")
    return PERSON.format(name=name) + "\n" + ANSWER.format(whom=name)


def what_they_know(now, schedules):
    """The same information each agent had when it made its request."""
    known = {n: f"Time now: {now['time']}\nRoom temperature now: {now['room']:.1f} C\n"
                + about_person(n, now["preferred"][n], schedules[n]) for n in "AB"}
    known["energy"] = f"Time now: {now['time']}\n\n" + describe(now["hour"], now["room"], now["outdoor"], now["price"])
    return known


def as_text(rounds):
    """All messages so far, for anyone to read."""
    return "".join(f"\nMessage {number}:\n" + "\n".join(
        f"{SPEAKERS[name]}: {json.dumps(message, ensure_ascii=False)}" for name, message in messages.items()) + "\n"
        for number, messages in enumerate(rounds, 1))


def talk(known, agents, present):
    """The two rounds. Within a round nobody sees the others' new messages yet."""
    requests = "\n".join(coordinator.request(who, agents[name]) if name in present
                         else coordinator.REMOVED[f"{name}_request"] for name, who in SPEAKERS.items())
    rounds, cost = [], 0.0
    for number in range(1, ROUNDS + 1):
        def speak(name):
            situation = SITUATION.format(known=known[name], requests=requests, messages=as_text(rounds),
                                         number=number, rounds=ROUNDS)
            return ask(instructions_for(name), situation, message_problem)
        with ThreadPoolExecutor(3) as pool:
            answers = dict(zip(present, pool.map(speak, present)))
        rounds.append({name: message for name, (message, _) in answers.items()})
        cost += sum(c for _, c in answers.values())
    return rounds, cost


def decide(now, agents, schedules, outdoors, remove=(), instructions=coordinator.INSTRUCTIONS):
    """Steps 2 to 4. `remove` is for the reason check: an agent that is taken away
    makes no request and takes no part in the discussion."""
    present = [name for name in SPEAKERS if f"{name}_request" not in remove]
    rounds, cost = talk(what_they_know(now, schedules), agents, present)
    answer, last_cost = coordinator.decide(
        now["time"], now["room"], now["setting"], agents["A"], agents["B"], agents["energy"], outdoors,
        remove, now["room_before"], FOR_COORDINATOR.format(messages=as_text(rounds)), instructions)[2:]
    return {"discussion": rounds, "answer": answer, "cost": cost + last_cost}
