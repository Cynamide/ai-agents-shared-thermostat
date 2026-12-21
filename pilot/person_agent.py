"""The agent that speaks for one person.

It knows only that person's preference and schedule, and the room temperature.
It does not know about the other person, the weather or the energy cost.
"""
from pilot.answer_format import setting_problem
from pilot.llm import ask

INSTRUCTIONS = """You speak for {name}, who lives in a shared house.
The house has one thermostat, and it is heated through the floor, so the room
takes hours to change temperature. The coordinator chooses a new setting every
4 hours.

Ask the coordinator for the thermostat temperature that is best for {name} over
the next 4 hours. Use only the information you are given.

Reply in JSON with exactly these six fields:
  "temperature": the thermostat setting you ask for, a number from 15 to 25
  "comfortable_from": the lowest temperature {name} is comfortable with
  "comfortable_to": the highest temperature {name} is comfortable with
  "home_now": true or false
  "next_change": the next time {name} leaves or comes home, copied in full
      from the schedule, such as "out from Monday 07:00 (in 3 hours)", or null if
      there is none
  "reason": one short sentence saying why you ask for this setting
"""

SITUATION = """Time now: {time}
Room temperature now: {room:.1f} C
{about}
"""

ABOUT_PERSON = """{name} prefers {preferred:.0f} C and is comfortable from {low:.0f} to {high:.0f} C.
{name}'s schedule: {schedule}"""


def about_person(name, preferred, schedule, band=1.0):
    return ABOUT_PERSON.format(name=name, preferred=preferred, schedule=schedule,
                               low=preferred - band, high=preferred + band)


def propose(name, preferred, time, room, schedule, band=1.0, instructions=INSTRUCTIONS):
    instructions = instructions.format(name=name)
    situation = SITUATION.format(time=time, room=room,
                                 about=about_person(name, preferred, schedule, band))
    answer, cost = ask(instructions, situation, setting_problem)
    return instructions, situation, answer, cost
