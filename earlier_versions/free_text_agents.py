"""The first version of the agents, which sent a free text message.

Kept only to check whether fixed fields work better (try_structured.py). The
agents know the same things as the ones in person_agent.py and energy_agent.py.
"""
from pilot import energy_agent
from pilot import person_agent

PERSON = """You speak for {name}, who lives in a shared house.
The house has one thermostat, and it is heated through the floor, so the room
takes hours to change temperature.

Ask the coordinator for the thermostat temperature that is best for {name} over
the next 4 hours. Use only the information you are given.

Reply in JSON with exactly these two fields:
  "temperature": the thermostat setting you ask for, a number from 15 to 25
  "message": one or two plain sentences to the coordinator saying why
"""

ENERGY = """You speak for energy use in a shared house.
The house has one thermostat, and it is heated through the floor by an electric
heat pump, so the room takes hours to change temperature.

Ask the coordinator for the thermostat temperature that is best for energy use
and cost over the next 4 hours. If several settings use the same least amount,
ask for the warmest of them.
The people's agents speak for comfort, so you do not need to.
Use only the information you are given.

Reply in JSON with exactly these two fields:
  "temperature": the thermostat setting you ask for, a number from 15 to 25
  "message": one to three plain sentences to the coordinator saying why, and
      giving the kWh and euro for warmer settings
"""


def propose_person(*known):
    return person_agent.propose(*known, instructions=PERSON)


def propose_energy(*known):
    return energy_agent.propose(*known, instructions=ENERGY)
