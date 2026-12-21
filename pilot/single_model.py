"""One language model that knows everything the four agents know between them.

Same goal, same claims and same number of decisions as the four agents. It is
asked once per decision, and nobody asks it for a temperature: it sees the
preferences, schedules, forecast and energy estimates directly.
"""
from pilot.answer_format import decision_problem
from pilot.coordinator import BALANCING, GOAL_AND_CLAIMS, HOUSE, about_outdoors, about_room
from pilot.energy_agent import describe
from pilot.llm import ask
from pilot.people import hours_later
from pilot.person_agent import about_person

INSTRUCTIONS = HOUSE + """
You are told what each person prefers, when they are home, and how much
electricity each setting would use. """ + GOAL_AND_CLAIMS.replace(
    "{FACTS}", '\n               "A_preference", "B_preference",').replace(
    "{REASONS}", '"room_temperature", "A_preference", "B_preference",\n      "electricity_use", "balancing_A_and_B"'
)

# What the model reads when one of the possible reasons is taken away.
REMOVED = {
    "room_temperature": "Room temperature now: not available",
    "A_preference": "Nothing is known about A's preference or schedule.",
    "B_preference": "Nothing is known about B's preference or schedule.",
    "electricity_use": "The forecast and the energy estimates are not available.",
}


def decide(time, hour, room, setting, people, outdoor, price, outdoors, remove=(),
           room_before=None):
    """`people` maps each name to (preferred temperature, schedule)."""
    parts = {
        "room_temperature": about_room(room, setting, room_before),
        "A_preference": about_person("A", *people["A"]),
        "B_preference": about_person("B", *people["B"]),
        "electricity_use": describe(hour, room, outdoor, price),
    }
    for reason in remove:
        parts[reason] = REMOVED[reason]
    situation = (f"Time now: {time}\n{parts['room_temperature']}\n"
                 f"{about_outdoors(*outdoors)}\n"
                 f"Thermostat setting until now: {setting} C\n"
                 f"This setting will apply from {time} to {hours_later(time, 4)}. "
                 f"Then you choose again.\n\n"
                 f"{parts['A_preference']}\n\n{parts['B_preference']}\n\n"
                 f"{parts['electricity_use']}\n")
    answer, cost = ask(INSTRUCTIONS, situation,
                       lambda answer: decision_problem(answer, [*REMOVED, BALANCING]))
    return INSTRUCTIONS, situation, answer, cost
