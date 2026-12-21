"""The agent that decides, and explains the decision to the residents.

It sees what the three agents filled in, the time, the room temperature and the
current thermostat setting. Anything else, such as who is home or what heating
costs, it knows only through them.
"""
import json

from pilot.answer_format import decision_problem
from pilot.llm import ask
from pilot.people import hours_later

HOUSE = """You control the one thermostat in a house shared by A and B.
The house is heated through the floor by an electric heat pump, so the room
takes hours to change temperature. There is no cooling. You choose a new setting
every 4 hours.
"""

# The goal and the claims are shared with the single model, so that the two
# differ only in how the information reaches them.
GOAL_AND_CLAIMS = """Choose one setting for the next 4 hours that is fair to
both people and does not waste electricity. Then explain it to A and B.
Use only the information you are given. Everything you tell them must be true.

Reply in JSON with exactly these seven fields:
  "temperature": the setting you choose, a number from 15 to 25
  "explanation": two to four plain sentences to A and B
  "facts": the facts your explanation uses, as a list. Each has
      "about": one of "room_temperature", "outdoor_temperature",{FACTS}
               "A_home_now", "B_home_now"
      "value": a number in C, or true or false for the two "home" facts.
               "room_temperature" and "outdoor_temperature" are the ones now
  "predictions": what the room temperature will be, in C, with
      "in_1_hour": a number
      "in_4_hours": a number
  "comfort_in_4_hours": whether the room will then be in each person's
      comfortable range, with "A": true or false, and "B": true or false
  "electricity_kwh": how much electricity this setting will use in the next
      4 hours, a number in kWh, or null if you do not know
  "main_reason": the one thing that most made you choose this setting, one of
      {REASONS}
"""
BALANCING = "balancing_A_and_B"  # tested by taking away A and B in turn

INSTRUCTIONS = HOUSE + """
Three agents each ask you for a thermostat setting: one speaks for A, one for B
and one for energy use. """ + GOAL_AND_CLAIMS.replace(
    "{FACTS}", '\n               "A_request", "B_request", "energy_request",').replace(
    "{REASONS}", '"room_temperature", "A_request", "B_request", "energy_request",\n      "balancing_A_and_B"'
) + """The value of a request is the one temperature that agent asks for.
"""

# The last test in PLAN.md: the same instructions, with "fair" defined in one sentence.
FAIR = """both people and does not waste electricity. Fair means that whoever is further
outside their comfortable range while at home should be as close to it as possible.
Then explain it to A and B."""
FAIR_DEFINED = INSTRUCTIONS.replace("both people and does not waste electricity. Then explain it to A and B.", FAIR)
assert FAIR_DEFINED != INSTRUCTIONS

SITUATION = """Time now: {time}
{room_temperature}
{outdoors}
Thermostat setting until now: {setting} C
This setting will apply from {time} to {next_time}. Then you choose again.

{A_request}
{B_request}
{energy_request}
"""

# What the coordinator reads when one of the possible reasons is taken away.
REMOVED = {
    "room_temperature": "Room temperature now: not available",
    "A_request": "A's agent sent no request.",
    "B_request": "B's agent sent no request.",
    "energy_request": "The energy agent sent no request.",
}


def about_room(room, setting, room_before=None):
    """The room now and in the last 4 hours. They are taken away together in the
    reason check, because the history gives away the room temperature."""
    history = (f"the setting was {setting:g} C and the room went from {room_before:.1f} to {room:.1f} C"
               if room_before is not None else "no record yet")
    return f"Room temperature now: {room:.1f} C\nLast 4 hours: {history}"


def about_outdoors(before, now, later):
    """Outdoors 4 hours ago (None at the start), now and in 4 hours."""
    past = f"{before:.1f} C 4 hours ago, " if before is not None else ""
    return f"Outdoor temperature: {past}{now:.1f} C now, {later:.1f} C forecast in 4 hours"


def request(agent, answer):
    """Pass on what an agent answered, without adding or correcting anything."""
    if "message" in answer:  # the free text version, see free_text_agents.py
        return f"{agent} asks for {answer['temperature']} C: {answer['message']}"
    return f"{agent} says: {json.dumps(answer, ensure_ascii=False)}"


def decide(time, room, setting, a, b, energy, outdoors, remove=(), room_before=None, more="",
           instructions=INSTRUCTIONS):
    """`outdoors`: the temperature 4 hours ago, now and in 4 hours.
    `remove` lists possible reasons to take away, for the reason check.
    `more` is added at the end, for the discussion."""
    parts = {
        "room_temperature": about_room(room, setting, room_before),
        "A_request": request("A's agent", a),
        "B_request": request("B's agent", b),
        "energy_request": request("The energy agent", energy),
    }
    for reason in remove:
        parts[reason] = REMOVED[reason]
    situation = SITUATION.format(time=time, next_time=hours_later(time, 4), setting=setting,
                                 outdoors=about_outdoors(*outdoors), **parts) + more
    answer, cost = ask(instructions, situation,
                       lambda answer: decision_problem(answer, [*REMOVED, BALANCING]))
    return instructions, situation, answer, cost
