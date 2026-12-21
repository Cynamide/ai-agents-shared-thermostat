"""The last test in PLAN.md: what changed in January when "fair" was defined in one sentence.

The measures and the limits were settled before the runs.
"""
from collections import Counter

from pilot.people import is_home
from analysis.tolerate_claims import explained, load

PAIRS = {"four agents": ("final/main_day16_four-agents_*", "fair/main_day16_four-agents-fair*", 1.57),
         "four agents with discussion": ("discussion/main_day16*", "fair/main_day16_four-agents-with*", 1.83)}


def average(values):
    return sum(values) / len(values)


def outside(run):
    """Average C outside the range: the worse-off person in every hour that someone is home, A and B."""
    worst, each = [], {"A": [], "B": []}
    for d in run:
        now = d["now"]
        for h, room in enumerate(d["room_by_hour"]):
            here = {n: max(0, abs(room - now["preferred"][n]) - 1) for n in "AB" if is_home(n, now["day"], now["hour"] + h)}
            for name, value in here.items():
                each[name].append(value)
            if here:
                worst.append(max(here.values()))
    return {"worse-off": average(worst), "A": average(each["A"]), "B": average(each["B"]), "kWh": sum(d["happened"]["kwh"] for d in run)}


def home(d):
    return "".join(n for n in "AB" if is_home(n, d["now"]["day"], d["now"]["hour"])) or "nobody"


if __name__ == "__main__":
    print("formula:", {k: round(v, 2) for k, v in outside(load("final/main_day16_formula*")[0]).items()})
    for name, (old, new, limit) in PAIRS.items():
        print(f"\n{name.upper()}")
        worst = {}
        for label, pattern in (("before", old), ("fair defined", new)):
            runs = load(pattern)
            rows, ds = [outside(r) for r in runs], [d for r in runs for d in r]
            worst[label] = [r["worse-off"] for r in rows]
            print(f"{label}: {len(runs)} runs, {len(ds)} decisions, {sum('failed' in d for d in ds)} failed")
            print("   ", "  ".join(f"{k} {average([r[k] for r in rows]):.2f} ({min(r[k] for r in rows):.2f} to {max(r[k] for r in rows):.2f})" for k in rows[0]))
            print("    average setting:", {who: round(average([d["setting"] for d in ds if home(d) == who]), 2) for who in ("AB", "B", "nobody")})
            print("    says B can tolerate less than 23:", sum(explained(d) for d in ds if "answer" in d), "| main reasons:",
                  dict(Counter(d["answer"]["main_reason"] for d in ds if "answer" in d).most_common(3)))
        if average(worst["fair defined"]) <= limit:
            verdict = "fixed most of it"
        elif max(worst["fair defined"]) < min(worst["before"]):
            verdict = "helped"
        else:
            verdict = "no clear change"
        print(f"    limit {limit}: {verdict}")
