"""What each version did when only B was home (Tuesdays and Thursdays, 07:00 to 20:00).

A question that came up after reading the results, so not planned.
"""
from pilot.people import DAYS, is_home
from analysis.tolerate_claims import load

GROUPS = {"halfway formula": "final/main*formula*", "one model": "final/main*one-model*",
          "four agents": "final/main*four*", "with discussion": "discussion/main*"}


def average(values):
    return sum(values) / len(values)


def only_b(d):
    day, clock = d["now"]["time"].split()
    return is_home("B", DAYS.index(day), int(clock[:2])) and not is_home("A", DAYS.index(day), int(clock[:2]))


if __name__ == "__main__":
    for name, pattern in GROUPS.items():
        every = [d for run in load(pattern) for d in run]
        ds = [d for d in every if only_b(d)]
        at = {t: average([d["setting"] for d in ds if d["now"]["time"].endswith(t)]) for t in ("08:00", "12:00", "16:00")}
        print(f"{name}: {len(ds)} of {len(every)} decisions, average setting {average([d['setting'] for d in ds]):.2f}",
              {t: round(v, 2) for t, v in at.items()})
        if "agents" in ds[0]:
            print("   first asked for:", {who: round(average([d["agents"][who]["temperature"] for d in ds]), 2) for who in ("A", "B", "energy")})
        if "answer" in ds[0]:
            stated = [f["value"] for d in ds for f in d["answer"]["facts"] if f["about"] == "A_home_now"]
            print(f"   said that A was out: {stated.count(False)} of the {len(stated)} times it stated whether A was home")
    cooled = [d for run in load(GROUPS["halfway formula"]) for d in run if d["start_day"] == 16 and d["now"]["time"] in ("Tuesday 20:00", "Thursday 20:00")]
    print("halfway formula, January, room when A came home:", [round(d["now"]["room"], 1) for d in cooled])
