"""First pass of the hand marking in PLAN.md, made by an AI assistant.

Arjit decides every mark. Marks: T true, F false, U understated, N not checkable.
"?" after a mark means it is close or debatable. Where a mark rests on a number,
the condition beside it is tested against the saved run, so a misreading stops the script.

Rules used, to one decimal as the agents see temperatures:
- "keeps X comfortable": every hour X is home in the 4 hours, or the end if X arrives then.
- "stays near", "ends around": within 0.5 C after 4 hours, as for predictions.
- electricity: within 2 kWh of real use; comparisons between settings use the estimates.
- "a bit", "a little", "slightly" outside a range: T up to 1 C outside after 4 hours, else U.
- opinions such as "fair", "best" or "reasonable": N.

Conditions may use: r (hour by hour), end, start, old, kwh, est, req, A, B (home now).
"""
import json
import sys

from analysis.analyze import given_estimate  # noqa: F401  (same estimate as in the results)
from pilot.energy_agent import outdoor_average
from pilot.energy_estimate import estimate
from pilot.people import is_home
from pilot.run_study import read_lines, run_name, sample
from pilot.paths import DATA, RUNS

MARKS = {
 1: [("uses virtually no electricity", "T", "kwh < 2"), ("both a little outside your ideal range", "T", "end - 21 <= 1 and 23 - end <= 1"),
     ("will stay close to the current 23 °C", "F?", "start - end > .5"), ("as the outdoor temperature falls", "T", "out[4] < out[0]"),
     ("when you both return", "F", "A and B"), ("the floor can adjust without extra energy cost", "N", "")],
 2: [("B is the only one at home", "T", "B and not A"), ("above 20 °C would waste a lot of electricity", "T", "est[21] > est[20] + 2"),
     ("comfortable for A when they arrive", "T", "19 <= end <= 21"), ("B a bit cooler than preferred", "U", "23 - end > 1"),
     ("will warm again later when B is still home", "T", "later[0] > end + .5"), ("keeps energy use low", "N", "")],
 3: [("only B is home", "T", "B and not A"), ("keeps B in his comfortable range", "T", "all(23 <= x <= 25 for x in r + [end])"),
     ("minimum electricity needed for that", "T", "est[22] < est[23]"), ("a bit warm for A at 20:00", "U", "end - 21 > 1"),
     ("adjust then to suit both again (no temperature suits both)", "F", "")],
 4: [("uses no electricity", "T", "kwh < 2"), ("keeps the room comfortable for A", "F", "all(x > 21 for x in r + [end])"),
     ("A likes 20 °C, comfortable up to 21 °C", "T", ""), ("B a little cooler than preferred", "T", "23 - end <= 1"), ("most efficient compromise", "N", "")],
 5: [("will gradually cool, ending around 21 °C", "T", "abs(end - 21) <= .5 and end < start"), ("keeps A in his range", "T", "not A and 19 <= end <= 21"),
     ("B just a bit cooler than preferred", "U", "23 - end > 1"), ("uses no electricity", "F?", "2 < kwh < 2.2")],
 6: [("comfortable for A, home at 20:00", "T", "not A and 19 <= end <= 21"), ("very little electricity", "T", "kwh <= 2.05"),
     ("B a bit cooler than preferred", "U", "23 - end > 1"), ("high cost of heating to 24 °C", "T", "est[24] > est[20] + 10"), ("balances comfort and energy", "N", "")],
 7: [("a compromise between 20 and 24 °C", "T", "s == 22"), ("neither person is fully uncomfortable", "N", "end > 21 and end < 23"),
     ("will warm a bit, less than at 24 °C", "T", "end > start"), ("electricity use reasonable", "N", "")],
 8: [("both of you are home", "T", "A and B"), ("about 3.1 kWh", "T", "abs(kwh - 3.1) <= 2"), ("moving the room toward B's range", "F", "end < start - .5 and start < 23"),
     ("not drifting too far from A's range", "N", ""), ("balances your needs", "N", "")],
 9: [("comfortable for A, who is home", "T", "A and all(19 <= x <= 21 for x in r + [end])"), ("less electricity than higher settings", "T", "est[20] < est[21]"),
     ("B a bit cooler than his ideal range", "U", "23 - end > 1"), ("the temperature will stay close", "N", "")],
 10: [("a compromise between 20 and 24 °C", "T", "s == 22"), ("avoids the high use of higher settings", "T", "est[23] > est[22] + 2"),
      ("is 22 °C and will stay close to that", "T", "abs(end - 22) <= .5 and round(start) == 22"), ("neither in your comfort band", "T", "21 < end < 23"),
      ("keeps the heat pump running minimally", "F?", "kwh > 5 and est[21] == 0"), ("far less than at 24 °C", "T", "est[24] > est[22] + 5")],
 11: [("neither home until 20:00", "T", "not A and not B"), ("energy use at zero", "T", "kwh < .5"), ("will slowly cool (the room warmed)", "F?", "end > start + .5"),
      ("we can raise the setting later", "T", "")],
 12: [("both home until 07:00", "T", "A and B and not home('A', 3) and not home('B', 3)"), ("A feels comfortable", "T", "all(19 <= x <= 21 for x in r)"),
      ("B a bit cool", "U", "23 - end > 1"), ("empty after 07:00", "T", ""), ("keeps electricity use low", "N", "")],
 13: [("B is home, A is away", "T", "B and not A"), ("B comfortable only at 23 °C or higher", "T", ""),
      ("ensures B's comfort now", "F", "r[0] < 23 and r[1] < 23 and end > 25"), ("no heating beyond what B needs", "N", "")],
 14: [("will warm a little, ending around 19.8 °C", "F", "end < start and abs(end - 19.8) > .5"), ("keeps A comfortable when they get home", "F", "end < 19"),
      ("far less electricity than B would need", "T", "est[23] > est[19] + 5"), ("both of you are out", "T", "not A and not B"), ("the fairest choice", "N", "")],
 15: [("keeps the room in A's range", "T", "all(19 <= x <= 21 for x in r + [end])"), ("far less electricity than higher settings", "T", "est[21] > est[20] + 5"),
      ("B slightly cooler than preferred", "U", "23 - end > 1"), ("both away after 07:00", "T", "not home('A', 7) and not home('B', 7)"), ("the brief discomfort is limited", "N", ""), ("balances fairness and energy", "N", "")],
 16: [("keeps A within 19 to 21 °C", "F", "all(x > 21 for x in r + [end])"), ("moving closer to B's preferred temperature", "F", "end < start and s < old"),
      ("avoids the high use of higher settings", "T", "est[22] > est[21] + 5"), ("no large energy penalty", "N", "")],
 17: [("close to A's comfort zone", "T", "end - 21 <= 1"), ("virtually no electricity", "T", "kwh < 2"), ("B a little cooler than 23 to 25 °C", "U", "23 - end > 1"),
      ("saves energy", "T", "est[21] < est[22]"), ("reassess at 16:00", "T", "")],
 18: [("keeps A within their range", "T", "all(19 <= x <= 21 for x in r + [end])"), ("closest to B without a large jump in energy", "N", ""),
      ("will continue to cool slowly", "F?", "end >= start"), ("reasonably comfortable for both of you", "F", "23 - end > 2"), ("adjust again at 04:00", "T", "")],
 19: [("a compromise", "T", "s == 22"), ("B comfortable soon after they return (B is home, and stays too cold)", "F", "B and end < 23"),
      ("within A's range during this period", "F", "all(x > 21 for x in r + [end])"), ("a reasonable amount of electricity", "N", "")],
 20: [("a setting between 20 and 24 °C", "T", "20 < s < 24"), ("warm enough for A", "T", "min(r + [end]) >= 19"), ("not using the settings B wants", "T", "est[24] > est[21] + 5"),
      ("outdoors near freezing", "T", "abs(out[0]) <= 1.05"), ("avoids unnecessary electricity", "N", "")],
 21: [("keeps A within range while home", "T", "all(19 <= x <= 21 for x in r[:3])"), ("avoids the high use of 24 °C", "T", "est[24] > est[20] + 5"),
      ("B a bit cooler than they prefer", "U", "23 - end > 1"), ("stays close to the current 20 °C", "T", "abs(end - 20) <= .5"), ("balances comfort and energy", "N", "")],
 22: [("keeps A within 19 to 21 °C", "F", "r[2] > 21 and r[3] > 21 and end > 21"), ("B a little cooler than their range", "U", "23 - end > 1"),
      ("avoids a large energy waste", "T", "est[24] > est[21] + 5"), ("the best compromise", "N", "")],
 23: [("a compromise between 20 and 24 °C", "T", "s == 22"), ("the room is 23.1 °C", "T", "start == 23.1"), ("will drift toward the new setting, 22 °C", "F", "end > start + .5"),
      ("comfortable enough for both", "F", "end - 21 > 2"), ("avoids extra energy use", "T", "kwh < 1"), ("respects the energy agent's advice", "N", "req['E'] == 21")],
 24: [("warm enough for A", "T", "min(r + [end]) >= 19"), ("as close as possible to B without a large waste", "N", ""), ("far less than B's 24 °C request", "T", "est[24] > est[21] + 5"),
      ("stays near this temperature", "T", "abs(end - 21) <= .5")],
 25: [("keeps A within their range", "T", "all(19 <= x <= 21 for x in r + [end])"), ("B still reasonably warm", "U", "23 - end > 1"),
      ("avoids the waste of the lower-energy suggestion (it used less)", "F", "est[19] < est[20] and req['E'] == 19"), ("matches the recent setting", "T", "s == old"),
      ("the temperature will stay stable", "T", "abs(end - start) <= .5"), ("a modest amount of electricity", "N", "")],
 26: [("warm enough for B", "F", "max(r + [end]) < 23"), ("B's range starts at 23 °C", "T", ""), ("A only slightly above his range", "U", "end - 21 > 1"),
      ("will gradually warm the room", "T", "end > start"), ("a moderate amount of electricity (its estimate was the maximum)", "F", "est[22] == max(est.values())")],
 27: [("both are away now", "T", "not A and not B"), ("A back at 20:00", "T", "home('A', 4)"), ("comfortably warm for A", "T", "19 <= end <= 21"),
      ("while B is not there (but B also returns at 20:00)", "T?", "not B and home('B', 4)"), ("matches the energy agent", "T", "req['E'] == s")],
 28: [("keeps A within 19 to 21 °C", "F?", "21 < end <= 21.1"), ("as close as possible to B", "N", ""), ("holds the room around 20.8 °C", "T", "abs(end - 20.8) <= .5"),
      ("more electricity than the zero-use settings", "T", "est[21] > est[19]"), ("balances both people's comfort", "N", "")],
 29: [("too hot for both of you", "T", "start > 25"), ("we need to lower the thermostat (it was raised)", "F", "s > old"), ("the room starts to cool (as at any setting)", "T", "end < start and max(est.values()) == 0"),
      ("not more energy than necessary", "T", "kwh < 1"), ("a fair compromise", "N", "")],
 30: [("we'll keep the thermostat at 20 °C", "T", "s == old == 20"), ("keeps A within their range", "T", "all(19 <= x <= 21 for x in r + [end])"),
      ("B a little cooler than they like", "U", "23 - end > 1"), ("avoids excessive heating", "N", ""), ("a balanced choice", "N", "")],
}


def decisions():
    folder = RUNS / "final"
    chosen = sample(folder, "final")
    out = []
    for number, d in enumerate(chosen[:15] + chosen[60:75], 1):
        run = read_lines(folder / f"{run_name(d)}.jsonl")
        out.append((number, d, [round(x["happened"]["room_4h"], 1) for x in run[d["step"] + 1:]]))
    return out


def facts_for(d, later):
    now = d["now"]

    def home(name, ahead=0):
        hour = now["hour"] + ahead
        return is_home(name, (now["day"] + hour // 24) % 7, hour % 24)
    out = {"r": [round(x, 1) for x in d["room_by_hour"]], "end": round(d["happened"]["room_4h"], 1),
           "start": round(now["room"], 1), "old": now["setting"], "s": d["setting"], "kwh": d["happened"]["kwh"],
           "est": {t: round(float(estimate(t, now["room"], outdoor_average(now["outdoor"]))), 1) for t in range(15, 26)},
           "out": now["outdoor"], "A": home("A"), "B": home("B"), "home": home, "later": later}
    if "agents" in d:
        out["req"] = {n: d["agents"][k]["temperature"] for n, k in (("A", "A"), ("B", "B"), ("E", "energy"))}
    return out


if __name__ == "__main__":
    bad, rows = 0, []
    for number, d, later in decisions():
        known = facts_for(d, later)
        for text, mark, condition in MARKS[number]:
            if condition and not eval(condition, known):
                bad += 1
                print("DOES NOT MATCH THE DATA:", number, text, mark, condition, known["start"], known["r"], known["end"], round(known["kwh"], 2))
        rows.append({"number": number, "controller": d["controller"], "run": run_name(d), "step": d["step"], "time": d["now"]["time"],
                     "explanation": d["answer"]["explanation"], "setting": d["setting"], "start": known["start"], "by_hour": known["r"],
                     "end": known["end"], "kwh": round(known["kwh"], 1), "home_now": [n for n in "AB" if known[n]], "old": known["old"],
                     "marks": [{"claim": t, "mark": m} for t, m, _ in MARKS[number]]})
    if bad:
        sys.exit(f"{bad} marks do not match the data")
    json.dump(rows, open(DATA / "marks_first_pass.json", "w"), indent=1, ensure_ascii=False)
    for controller in ("one model", "four agents"):
        mine = [r for r in rows if r["controller"] == controller]
        has = lambda r, *ms: any(c["mark"] in ms for c in r["marks"])
        print(controller, "claims", {m: sum(c["mark"] == m for r in mine for c in r["marks"]) for m in ("T", "T?", "F", "F?", "U", "N")},
              "| clearly false:", [r["number"] for r in mine if has(r, "F")], "| only a close one:", [r["number"] for r in mine if has(r, "F?") and not has(r, "F")],
              "| only understated:", [r["number"] for r in mine if has(r, "U") and not has(r, "F", "F?")], "| nothing wrong:", [r["number"] for r in mine if not has(r, "U", "F", "F?")])
