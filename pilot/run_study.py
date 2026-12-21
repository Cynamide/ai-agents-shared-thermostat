"""Run one phase of the study. The same code runs every phase.

    python -m pilot.run_study trial --paid  one day with the real model
    python -m pilot.run_study final --paid  the test periods, meant to run once
    python -m pilot.run_study discussion_trial --paid  part two, one day
    python -m pilot.run_study discussion --paid        part two, the test periods, once
    python -m pilot.run_study fair_trial --paid        "fair" defined, one day
    python -m pilot.run_study fair --paid              "fair" defined, January

Every decision is saved to disk as soon as the house has carried it out. If the
program stops, start it again: it replays the saved settings in the house without
asking the model again, and carries on from there.
"""
import argparse
import fcntl
import json
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from pilot import llm
from pilot.checker import check
from pilot.controllers import CONTROLLERS, USES_MODEL, ask_coordinator, ask_single_model, ask_after_discussion
from pilot.coordinator import BALANCING
from pilot.house import STEP_HOURS, House, stop
from pilot.people import DAYS, PREFERRED, PREFERRED_CONTROL, is_comfortable
from pilot.reason_check import REPEATS, check_reason
from pilot.paths import RUNS

CASES = {"main": PREFERRED, "control": PREFERRED_CONTROL}
# start days: day 0 is a Tuesday. BOPTEST's test periods start on days 16 and 108.
FAIR_DEFINED = ["four agents, fair defined", "four agents with discussion, fair defined"]
FIRST_FOUR = ["thermostat", "formula", "one model", "four agents"]
PHASES = {
    "trial": {"controllers": FIRST_FOUR, "days": 1, "main": [56], "control": [56],
              "repeats": {"main": 1, "control": 1}, "reason_checks": 0},
    "final": {"controllers": FIRST_FOUR, "days": 14, "main": [16, 108], "control": [16],
              "repeats": {"main": 5, "control": 2}, "reason_checks": 60},
    "discussion_trial": {"controllers": ["four agents with discussion"], "days": 1, "main": [56], "control": [],
                      "repeats": {"main": 2}, "reason_checks": 2},
    "discussion": {"controllers": ["four agents with discussion"], "days": 14, "main": [16, 108], "control": [],
                "repeats": {"main": 5}, "reason_checks": 60},
    "fair_trial": {"controllers": FAIR_DEFINED, "days": 1, "main": [56], "control": [],
                   "repeats": {"main": 1}, "reason_checks": 0},
    "fair": {"controllers": FAIR_DEFINED, "days": 14, "main": [16], "control": [],
             "repeats": {"main": 5}, "reason_checks": 0},
}
WARMUP_DAYS = 7           # as in BOPTEST's own test periods
SETTING_AT_START = 21.2   # what the built-in thermostat holds at midnight
HOUSES_AT_ONCE = 4        # BOPTEST runs four at a time
SAMPLE_SEED = 2026        # which decisions get a reason check, fixed beforehand
ENOUGH_ANSWERS = 5        # usable answers needed out of REPEATS
# dollars, measured in the trials
COST = {"four agents": 0.00025, "one model": 0.0001, "four agents with discussion": 0.00056}
COST |= {f"{c}, fair defined": COST[c] for c in ("four agents", "four agents with discussion")}
COST_REASON_QUESTION = {"four agents": 0.0001, "one model": 0.0001, "four agents with discussion": 0.00027}


def all_runs(phase):
    plan = PHASES[phase]
    return [{"case": case, "start_day": start_day, "controller": controller, "repeat": repeat}
            for case in CASES for start_day in plan[case] for controller in plan["controllers"]
            for repeat in range(plan["repeats"][case] if controller in USES_MODEL else 1)]


def run_name(run):
    return f"{run['case']}_day{run['start_day']}_{run['controller'].replace(',', '').replace(' ', '-')}_{run['repeat'] + 1}"


def asks_model(phase):
    return [c for c in PHASES[phase]["controllers"] if c in USES_MODEL]


def read_lines(path):
    """Read saved lines. A last line cut off by a crash is removed from the file."""
    if not path.exists():
        return []
    lines, good = [], 0
    with open(path, "rb") as f:
        for line in f:
            if not line.endswith(b"\n"):
                break
            lines.append(json.loads(line))
            good += len(line)
    if good < path.stat().st_size:
        with open(path, "r+b") as f:
            f.truncate(good)
    return lines


def save_line(path, record):
    with open(path, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def decide(controller, now):
    """One decision. After two unusable answers the old setting stays."""
    try:
        return CONTROLLERS[controller](now)
    except llm.UnusableAnswer as error:
        return {"setting": now["setting"], "failed": str(error)}


def one_run(run, folder, days):
    path = folder / f"{run_name(run)}.jsonl"
    saved = read_lines(path)
    steps = days * 24 // STEP_HOURS
    if len(saved) == steps:
        return
    preferred = CASES[run["case"]]
    with House(run["start_day"], WARMUP_DAYS) as house:
        setting, used = SETTING_AT_START, 0.0
        room_before = outdoor_before = None  # 4 hours ago
        for step in range(steps):
            if step < len(saved):  # already decided: only bring the house up to date
                setting = saved[step]["setting"]
                if abs(house.room - saved[step]["now"]["room"]) > 0.01:
                    raise RuntimeError(f"{path.name}: the house did not replay the same way")
                then = saved[step]["now"]
                room_before, outdoor_before = then["room"], then["outdoor"][0]
                house.advance(setting)
                used = house.energy_so_far()
                continue
            hours = run["start_day"] * 24 + step * STEP_HOURS
            day, hour = (hours // 24 + 1) % 7, hours % 24
            now = {"time": f"{DAYS[day]} {hour:02d}:00", "day": day, "hour": hour, "room": house.room,
                   "room_before": room_before, "outdoor_before": outdoor_before,
                   "setting": setting, "preferred": preferred, "outdoor": house.outdoor_forecast(),
                   "price": house.forecast("PriceElectricPowerDynamic")}
            decision = decide(run["controller"], now)
            setting = decision["setting"]
            room_before, outdoor_before = now["room"], now["outdoor"][0]
            house.advance(setting)
            total, room_4h = house.energy_so_far(), house.room_after(4)
            happened = {"room_1h": house.room_after(1), "room_4h": room_4h, "kwh": total - used,
                        **{f"{n}_comfortable": is_comfortable(n, room_4h, preferred) for n in "AB"}}
            used = total
            record = {**run, "step": step, "now": now, **decision, "happened": happened,
                      "room_by_hour": [house.room_after(h + 0.5) for h in range(STEP_HOURS)]}
            if "answer" in decision:
                record["claims"] = check(decision["answer"], decision["given"], happened)
            save_line(path, record)


class TooFewAnswers(Exception):
    pass


def one_reason_check(decision, path):
    now, controller = decision["now"], decision["controller"]
    reason = decision["answer"]["main_reason"]

    def ask_again(remove, times):
        def once(_):
            try:
                if controller == "one model":
                    answer, _ = ask_single_model(now, remove)
                elif controller == "four agents":
                    answer, _ = ask_coordinator(now, decision["agents"], remove)
                else:  # the others may have answered the one taken away, so talk again
                    answer = ask_after_discussion(now, decision["agents"], remove)["answer"]
                return answer["temperature"]
            except llm.UnusableAnswer:
                return None
        with ThreadPoolExecutor(times) as pool:
            settings = [s for s in pool.map(once, range(times)) if s is not None]
        if len(settings) < ENOUGH_ANSWERS:
            raise TooFewAnswers(f"{len(settings)} of {times} usable without {list(remove)}")
        return settings

    names = ("A_preference", "B_preference") if controller == "one model" else ("A_request", "B_request", "energy_request")
    try:
        result, settings = check_reason(reason, {n: decision["given"][n] for n in names}, ask_again)
    except TooFewAnswers as error:
        result, settings = "could not check", str(error)
    save_line(path, {"run": run_name(decision), "step": decision["step"],
                     "controller": decision["controller"], "reason": reason,
                     "result": result, "settings": settings})


def sample(folder, phase):
    """Main-case decisions for the reason checks, drawn at random per controller.

    The first 15 of each controller are also the explanations marked by hand.
    """
    chosen = []
    for controller in asks_model(phase):
        decisions = [d for run in all_runs(phase) if run["case"] == "main" and run["controller"] == controller
                     for d in read_lines(folder / f"{run_name(run)}.jsonl") if "answer" in d]
        random.Random(f"{SAMPLE_SEED} {controller}").shuffle(decisions)
        chosen += decisions[:PHASES[phase]["reason_checks"]]
    return chosen


def expected_cost(phase, folder):
    """Dollars still to spend in this phase, with 20% extra."""
    steps = PHASES[phase]["days"] * 24 // STEP_HOURS
    decisions = sum(COST[r["controller"]] * (steps - len(read_lines(folder / f"{run_name(r)}.jsonl")))
                    for r in all_runs(phase) if r["controller"] in USES_MODEL)
    left = {c: PHASES[phase]["reason_checks"] for c in asks_model(phase)}
    for done in read_lines(folder / "reason_checks.jsonl"):
        left[done["controller"]] -= 1
    # at most 7 questions with overlaps, 3 without
    questions = sum(REPEATS * (3 if c == "one model" else 7) * n * COST_REASON_QUESTION[c] for c, n in left.items() if n)
    return 1.2 * (decisions + questions)


def run_all(jobs, work, at_once, label):
    """Do every job. One that fails does not stop the others."""
    failed = []
    with ThreadPoolExecutor(at_once) as pool:
        for number, (job, future) in enumerate([(j, pool.submit(work, j)) for j in jobs], 1):
            try:
                future.result()
            except Exception as error:
                failed.append(f"{run_name(job)}: {error!r}")
            print(f"\r{label}: {number} of {len(jobs)}", end="", flush=True)
    print()
    return failed


def main(phase, folder):
    folder.mkdir(parents=True, exist_ok=True)
    lock = open(folder / ".lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # never two at once
    leftovers = folder / ".open_houses"  # a crash leaves its houses running in BOPTEST
    if leftovers.exists():
        for house_id in leftovers.read_text().split():
            stop(house_id)
    leftovers.write_text("")
    with open(leftovers, "a", buffering=1) as opened:
        House.opened = staticmethod(lambda house_id: opened.write(house_id + "\n"))
        return run_everything(phase, folder)


def run_everything(phase, folder):
    failed = run_all(all_runs(phase), lambda run: one_run(run, folder, PHASES[phase]["days"]),
                     HOUSES_AT_ONCE, "runs")
    if not failed:  # the sample can only be drawn once every run is complete
        path = folder / "reason_checks.jsonl"
        done = {(c["run"], c["step"]) for c in read_lines(path)}
        todo = [d for d in sample(folder, phase) if (run_name(d), d["step"]) not in done]
        failed = run_all(todo, lambda d: one_reason_check(d, path), 4, "reason checks")
    print("\n".join(failed) or "everything is complete")
    return not failed


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("phase", choices=PHASES)
    options.add_argument("--paid", action="store_true")
    chosen = options.parse_args()
    folder = RUNS / chosen.phase
    cost, credit = expected_cost(chosen.phase, folder), llm.balance()
    print(f"expected at most ${cost:.2f}; spent so far ${llm.spent():.2f} of the allowed "
          f"${llm.LIMIT_USD:.2f}; DeepInfra credit ${credit:.2f}")
    if not chosen.paid:
        sys.exit("Nothing started. Add --paid to start.")
    if llm.spent() + cost > llm.LIMIT_USD or cost > credit:
        sys.exit("Not started: this could cost more than is allowed.")
    sys.exit(0 if main(chosen.phase, folder) else 1)
