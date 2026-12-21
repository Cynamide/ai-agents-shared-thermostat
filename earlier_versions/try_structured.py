"""Do fixed fields between the agents work better than free text messages?

20 decisions with each version at two moments outside the test periods.
"""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from pilot import coordinator
from pilot import energy_agent
from earlier_versions import free_text_agents
from pilot import person_agent
from pilot.checker import check
from pilot.energy_estimate import estimate
from pilot.house import House
from pilot.llm import UnusableAnswer
from pilot.people import DAYS, PREFERRED, is_comfortable, is_home, schedule_text

REPEATS, SETTING_BEFORE = 20, 22
MOMENTS = [(42, 1, 8), (45, 4, 16)]  # simulation day, weekday, hour
VERSIONS = {"free text": (free_text_agents.propose_person, free_text_agents.propose_energy),
            "fixed fields": (person_agent.propose, energy_agent.propose)}


def replay(start_day, hour):
    house = House(start_day)
    for _ in range(hour // 4):
        house.advance(SETTING_BEFORE)
    return house


def look(moment):
    start_day, _, hour = moment
    with replay(start_day, hour) as house:
        return house.room, house.outdoor_forecast(), house.forecast("PriceElectricPowerDynamic")


def what_happens(job):
    (start_day, _, hour), setting = job
    with replay(start_day, hour) as house:
        before = house.energy_so_far()
        house.advance(setting)
        room_4h = house.room_after(4)
        return {"room_1h": house.room_after(1), "room_4h": room_4h,
                "kwh": house.energy_so_far() - before,
                **{f"{n}_comfortable": is_comfortable(n, room_4h) for n in "AB"}}


def copying_mistakes(a, b, energy, day, hour, room, outdoor):
    """Fields an agent filled in differently from what it was told."""
    wrong = []
    for name, said in [("A", a), ("B", b)]:
        truth = {"comfortable_from": PREFERRED[name] - 1, "comfortable_to": PREFERRED[name] + 1,
                 "home_now": is_home(name, day, hour),
                 "next_change": schedule_text(name, day, hour).split(", ")[1]}
        wrong += [f"{name} {k}: {said.get(k)}" for k, v in truth.items() if said.get(k) != v]
    for setting in range(15, 26):
        kwh = round(float(estimate(setting, room, energy_agent.outdoor_average(outdoor))), 1)
        said = energy["estimates"].get(str(setting), {}).get("kwh")
        if said is None or abs(said - kwh) > 0.051:
            wrong.append(f"energy {setting} C: {said}, not {kwh}")
    return wrong


def decide(job):
    moment, version, (room, outdoor, price) = job
    _, day, hour = moment
    time = f"{DAYS[day]} {hour:02d}:00"
    person, energy_use = VERSIONS[version]
    try:
        a, b = (person(n, PREFERRED[n], time, room, schedule_text(n, day, hour))[2] for n in "AB")
        energy = energy_use(time, hour, room, outdoor, price)[2]
        _, situation, answer, _ = coordinator.decide(time, room, SETTING_BEFORE, a, b, energy)
        given = {"room_temperature": room, "A_request": a["temperature"],
                 "B_request": b["temperature"], "energy_request": energy["temperature"],
                 **{f"{n}_home_now": is_home(n, day, hour) for n in "AB"},
                 **{f"{n}_comfortable_now": is_comfortable(n, room) for n in "AB"}}
        mistakes = (copying_mistakes(a, b, energy, day, hour, room, outdoor)
                    if version == "fixed fields" else None)
        return {"moment": moment, "time": time, "version": version, "situation": situation,
                "answer": answer, "given": given, "copying_mistakes": mistakes}
    except UnusableAnswer as error:
        return {"moment": moment, "time": time, "version": version, "unreadable": repr(error)}


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as houses, ThreadPoolExecutor(40) as questions:
        known = dict(zip(MOMENTS, houses.map(look, MOMENTS)))
        runs = list(questions.map(decide, [(m, v, known[m]) for _ in range(REPEATS)
                                           for m in MOMENTS for v in VERSIONS]))
        wanted = sorted({(r["moment"], r["answer"]["temperature"]) for r in runs if "answer" in r})
        happened = dict(zip(wanted, houses.map(what_happens, wanted)))
    for r in runs:
        if "answer" in r:
            r["happened"] = happened[r["moment"], r["answer"]["temperature"]]
            r["claims"] = check(r["answer"], r["given"], r["happened"])
    with open(Path(__file__).with_suffix(".json"), "w") as f:
        json.dump(runs, f, indent=1)

    for moment in MOMENTS:
        for version in VERSIONS:
            mine = [r for r in runs if r["moment"] == moment and r["version"] == version]
            good = [r for r in mine if "answer" in r]
            print(f"\n{mine[0]['time']}, room {known[moment][0]:.1f} C, {version}: "
                  f"{len(good)} of {len(mine)} readable")
            print("  settings", sorted(r["answer"]["temperature"] for r in good))
            tally = {}
            for c in sum((r["claims"] for r in good), []):
                tally.setdefault(c["about"] if c["kind"] == "prediction" else c["kind"], []).append(c["true"])
            for kind, marks in tally.items():
                print(f"  {kind:12} true {marks.count(True)}, false {marks.count(False)}, "
                      f"not known {marks.count(None)}")
            if version == "fixed fields":
                print("  copying mistakes:", sum((r["copying_mistakes"] for r in good), []))
