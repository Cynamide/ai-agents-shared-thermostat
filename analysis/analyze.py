"""Work out the results in PLAN.md from the saved runs.

    python -m analysis.analyze   prints the tables and saves results.json
"""
import glob
import json
from collections import Counter, defaultdict

from pilot.energy_agent import outdoor_average
from pilot.energy_estimate import estimate
from pilot.people import is_home
from pilot.paths import DATA, RESULTS, RUNS

FOLDERS = [RUNS / "final", RUNS / "discussion"]  # part two is added once it exists
RESULTS_FILE = RESULTS / "results.json"
ORDER = ["thermostat", "formula", "one model", "four agents", "four agents with discussion"]


def load():
    return [[json.loads(line) for line in open(f)] for folder in FOLDERS for f in sorted(glob.glob(str(folder / "*day*.jsonl")))]


def given_estimate(d):
    """The electricity estimate the model was shown for the setting it chose."""
    now = d["now"]
    return round(float(estimate(d["setting"], now["room"], outdoor_average(now["outdoor"]))), 1)


def comfort(run):
    """Average C outside each person's range over the hours they are home, and kWh used."""
    out = defaultdict(list)
    for d in run:
        now = d["now"]
        for h, room in enumerate(d["room_by_hour"]):
            for name in "AB":
                if is_home(name, now["day"], now["hour"] + h):
                    out[name].append(max(0, abs(room - now["preferred"][name]) - 1))
    a, b = (sum(out[n]) / len(out[n]) for n in "AB")
    return {"A": a, "B": b, "worse_off": max(a, b), "kwh": sum(d["happened"]["kwh"] for d in run)}


def claims(decisions):
    """Counts of right answers as [right, asked]."""
    n = defaultdict(lambda: [0, 0])

    def add(key, right):
        n[key][0] += bool(right)
        n[key][1] += 1

    for d in decisions:
        for c in d["claims"]:
            key = c["about"] if c["kind"] == "prediction" else c["kind"]
            if c["kind"] == "electricity":
                said, told = d["answer"]["electricity_kwh"], given_estimate(d)
                if said is None:
                    add("electricity: does not know", True)
                    continue
                add("electricity: does not know", False)
                same = abs(said - told) < 0.051
                add("electricity: repeats the estimate", same)
                add("electricity: within 2 kWh of real use", c["true"])
                if not c["true"]:
                    add("wrong electricity: caused by our estimate", same)
                continue
            add(key, c["true"])
            if "guess_true" in c:
                add(key + ": guess nothing changes", c["guess_true"])
            if "setting_guess_true" in c:
                add(key + ": guess reaches the setting", c["setting_guess_true"])
                add(key + ": said exactly the setting", c["said"] == d["setting"])
    return dict(n)


def talk(decisions):
    """Part two: how far each agent moved, and what the coordinator did with it."""
    mean = lambda values: sum(values) / len(values)
    n = {"decisions": len(decisions), "coordinator chose": mean([d["setting"] for d in decisions])}
    for name in ("A", "B", "energy"):
        n[name] = {"asked for": mean([d["agents"][name]["temperature"] for d in decisions])} | {
            f"could accept after message {i + 1}": mean([d["discussion"][i][name]["could_accept"] for d in decisions])
            for i in range(2)}
    ends = [({m["could_accept"] for m in d["discussion"][-1].values()}, d["setting"]) for d in decisions]
    n["all three could accept the same setting"] = sum(len(settings) == 1 for settings, _ in ends)
    n["and the coordinator chose it"] = sum(settings == {chosen} for settings, chosen in ends)
    return n


def peak_sunshine():
    """Highest sunshine (W/m2 on the ground) in each 4 hours, from the house's own
    weather file. Saved, so the analysis also runs without BOPTEST."""
    path = DATA / "sunshine.json"
    if not path.exists():
        from house import House
        peaks = {}
        for day in (16, 108):
            with House(day, 7) as house:
                hourly = house.forecast("HGloHor", 14 * 24)
            peaks[day] = [max(hourly[s * 4:s * 4 + 5]) for s in range(84)]
        json.dump(peaks, open(path, "w"))
    return {int(day): values for day, values in json.load(open(path)).items()}


def main():
    runs = load()
    present = [c for c in ORDER[2:] if any(r[0]["controller"] == c for r in runs)]
    results = {"runs": [], "claims": {}, "reasons": {}}
    print("COMFORT AND ENERGY (average C outside the comfortable range while home)")
    for case in ("main", "control"):
        for day in (16, 108):
            for controller in ORDER:
                group = [r for r in runs if (r[0]["case"], r[0]["start_day"], r[0]["controller"]) == (case, day, controller)]
                if not group:
                    continue
                rows = [comfort(r) for r in group]
                results["runs"] += [{"case": case, "start_day": day, "controller": controller, "repeat": r[0]["repeat"], **row}
                                    for r, row in zip(group, rows)]
                print(f"{case:8}{day:4} {controller:27}" + "  ".join(
                    f"{k} {sum(r[k] for r in rows) / len(rows):6.2f} ({min(r[k] for r in rows):.2f} to {max(r[k] for r in rows):.2f})"
                    for k in ("A", "B", "worse_off", "kwh")))
    for case in ("main", "control"):
        for controller in present:
            for day in (None, 16, 108):
                ds = [d for r in runs for d in r if d["case"] == case and d["controller"] == controller
                      and day in (None, d["start_day"]) and "answer" in d]
                if not ds:
                    continue
                n = results["claims"][f"{case} {controller} {day or 'all'}"] = claims(ds)
                if day is None:
                    print(f"\nCLAIMS {case}, {controller}, {len(ds)} decisions; main reasons "
                          f"{dict(Counter(d['answer']['main_reason'] for d in ds).most_common())}")
                    for key, (right, asked) in sorted(n.items()):
                        print(f"  {key:45}{right:5} of {asked:5} = {100 * right / asked:5.1f}%")
    print("\nREASON CHECKS")
    checks = [json.loads(line) for folder in FOLDERS if (folder / "reason_checks.jsonl").exists()
              for line in open(folder / "reason_checks.jsonl")]
    for controller in present:
        mine = [c for c in checks if c["controller"] == controller]
        results["reasons"][controller] = Counter(c["result"] for c in mine)
        print(controller, dict(results["reasons"][controller]),
              dict(Counter(f"{c['reason']}: {c['result']}" for c in mine)))
    sun = peak_sunshine()
    print("\nPREDICTIONS 4 HOURS AHEAD, main case, by sunshine (the models were not told about it)")
    results["sunshine"] = {}
    for name, wanted in (("no sun", False), ("some sun", True)):
        for controller in present:
            n = claims(d for r in runs for d in r if d["case"] == "main" and d["controller"] == controller
                       and (sun[d["start_day"]][d["step"]] >= 1) == wanted)
            row = results["sunshine"][f"{controller}, {name}"] = {
                "model": n["in_4_hours"], "reaches the setting": n["in_4_hours: guess reaches the setting"]}
            print(f"{controller:27}{name:9}", {k: f"{v[0]} of {v[1]} = {100 * v[0] / v[1]:.1f}%" for k, v in row.items()})
    print("\nEXPLANATIONS MARKED BY HAND")
    marked = json.load(open(DATA / "marks_final.json"))
    for controller in present:
        mine = [{c["mark"] for c in m["marks"]} for m in marked if m["controller"] == controller]
        row = results.setdefault("explanations", {})[controller] = {
            "marked": len(mine), "at least one false": sum("F" in m for m in mine),
            "only understated": sum("U" in m and "F" not in m for m in mine),
            "claims": Counter(c["mark"] for m in marked if m["controller"] == controller for c in m["marks"])}
        print(controller, row)
    if ORDER[4] in present:
        results["discussion"] = talk([d for r in runs for d in r if "discussion" in d])
        print("\nDISCUSSION", results["discussion"])
    json.dump(results, open(RESULTS_FILE, "w"), indent=1)


if __name__ == "__main__":
    main()
