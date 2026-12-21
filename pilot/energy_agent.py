"""The agent that speaks for energy use.

It knows the weather forecast, the electricity price and an estimate of what
each thermostat setting would use. It does not know who lives in the house,
what they prefer or when they are home.
"""
from pilot.answer_format import setting_problem
from pilot.energy_estimate import estimate
from pilot.llm import ask

INSTRUCTIONS = """You speak for energy use in a shared house.
The house has one thermostat, and it is heated through the floor by an electric
heat pump, so the room takes hours to change temperature.

Ask the coordinator for the thermostat temperature that is best for energy use
and cost over the next 4 hours. If several settings use the same least amount,
ask for the warmest of them.
The people's agents speak for comfort, so you do not need to.
Use only the information you are given.

Reply in JSON with exactly these three fields:
  "temperature": the thermostat setting you ask for, a number from 15 to 25
  "estimates": the estimate for every setting from "15" to "25", each with
      "kwh": a number
      "euro": a number
  "reason": one short sentence saying why you ask for this setting
"""


def average(values):
    return sum(values) / len(values)


def outdoor_average(outdoor, start=0):
    """Average over 4 hours, both ends included, as when the estimate was fitted."""
    return average(outdoor[start:start + 5])


def describe(hour, room, outdoor, price):
    """Write what the agent knows. `outdoor` and `price` are hourly, 24 hours ahead."""
    lines = ["Forecast:"]
    for start in range(0, 24, 4):
        lines.append(f"  {(hour + start) % 24:02d}:00 to {(hour + start + 4) % 24:02d}:00: "
                     f"outdoor {outdoor_average(outdoor, start):.1f} C, "
                     f"electricity {average(price[start:start + 4]):.3f} euro per kWh")
    lines += ["", "Estimated electricity for the next 4 hours, by thermostat setting:"]
    for setting in range(15, 26):
        kwh = float(estimate(setting, room, outdoor_average(outdoor)))
        lines.append(f"  {setting} C: {kwh:.1f} kWh, {kwh * average(price[:4]):.2f} euro")
    return "\n".join(lines)


def propose(time, hour, room, outdoor, price, instructions=INSTRUCTIONS):
    situation = f"Time now: {time}\n\n" + describe(hour, room, outdoor, price)
    answer, cost = ask(instructions, situation, setting_problem)
    return instructions, situation, answer, cost
