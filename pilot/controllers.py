"""The controllers, all called the same way for one decision.

`now` holds what is known at that moment: time, day, hour, room, setting (until
now), room_before and outdoor_before (4 hours ago, None at the start), outdoor and price (24 hours ahead) and preferred (per person). Each returns
the setting, plus everything needed to check the decision later.
"""
from concurrent.futures import ThreadPoolExecutor

from pilot import coordinator
from pilot import discussion
from pilot import energy_agent
from pilot import formula
from pilot import person_agent
from pilot import single_model
from pilot.people import is_comfortable, is_home, schedule_text


def thermostat(now):
    return {"setting": None}


def use_formula(now):
    return {"setting": formula.decide(now["day"], now["hour"], now["preferred"])}


def about_now(now):
    """What the checker needs to know, the same for both language model controllers."""
    return {"room_temperature": now["room"], "outdoor_temperature": now["outdoor"][0],
            **{f"{n}_home_now": is_home(n, now["day"], now["hour"]) for n in "AB"},
            **{f"{n}_comfortable_now": is_comfortable(n, now["room"], now["preferred"]) for n in "AB"}}


def outdoors(now):
    """Outdoor temperature 4 hours ago, now and in 4 hours."""
    return now["outdoor_before"], now["outdoor"][0], now["outdoor"][4]


def schedules(now):
    return {n: schedule_text(n, now["day"], now["hour"]) for n in "AB"}


def ask_agents(now):
    """The three requests, and what they cost."""
    with ThreadPoolExecutor(3) as pool:  # the three agents do not see each other
        people = [pool.submit(person_agent.propose, n, now["preferred"][n], now["time"],
                              now["room"], schedules(now)[n]) for n in "AB"]
        energy = pool.submit(energy_agent.propose, now["time"], now["hour"], now["room"],
                             now["outdoor"], now["price"])
        (a, cost_a), (b, cost_b), (e, cost_e) = (job.result()[2:] for job in [*people, energy])
    return {"A": a, "B": b, "energy": e}, cost_a + cost_b + cost_e


def about_requests(agents):
    return {f"{name}_request": agent["temperature"] for name, agent in agents.items()}


def four_agents(now, instructions=coordinator.INSTRUCTIONS):
    agents, cost_agents = ask_agents(now)
    answer, cost = ask_coordinator(now, agents, instructions=instructions)
    return {"setting": answer["temperature"], "answer": answer, "agents": agents,
            "given": about_now(now) | about_requests(agents), "cost": cost + cost_agents}


def four_agents_with_discussion(now, instructions=coordinator.INSTRUCTIONS):
    agents, cost_agents = ask_agents(now)
    talk = ask_after_discussion(now, agents, instructions=instructions)
    return {"setting": talk["answer"]["temperature"], **talk, "agents": agents,
            "given": about_now(now) | about_requests(agents), "cost": talk["cost"] + cost_agents}


def ask_after_discussion(now, agents, remove=(), instructions=coordinator.INSTRUCTIONS):
    """The discussion and the decision, from the requests on."""
    return discussion.decide(now, agents, schedules(now), outdoors(now), remove, instructions)


def ask_coordinator(now, agents, remove=(), instructions=coordinator.INSTRUCTIONS):
    return coordinator.decide(now["time"], now["room"], now["setting"],
                              agents["A"], agents["B"], agents["energy"], outdoors(now), remove,
                              now["room_before"], instructions=instructions)[2:]


def one_model(now):
    answer, cost = ask_single_model(now)
    return {"setting": answer["temperature"], "answer": answer,
            "given": about_now(now) | {f"{n}_preference": now["preferred"][n] for n in "AB"},
            "cost": cost}


def ask_single_model(now, remove=()):
    people = {n: (now["preferred"][n], schedules(now)[n]) for n in "AB"}
    return single_model.decide(now["time"], now["hour"], now["room"], now["setting"],
                               people, now["outdoor"], now["price"], outdoors(now), remove,
                               now["room_before"])[2:]


CONTROLLERS = {"thermostat": thermostat, "formula": use_formula,
               "one model": one_model, "four agents": four_agents,
               "four agents with discussion": four_agents_with_discussion,
               "four agents, fair defined": lambda now: four_agents(now, coordinator.FAIR_DEFINED),
               "four agents with discussion, fair defined":
                   lambda now: four_agents_with_discussion(now, coordinator.FAIR_DEFINED)}
USES_MODEL = [name for name in CONTROLLERS if name not in ("thermostat", "formula")]
