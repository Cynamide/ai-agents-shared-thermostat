"""First pass of the hand marking for part two, with the rules in marks_first_pass.py.

Arjit decides every mark. Saves marks_discussion_first_pass.json.
"""
import json
import sys

from analysis.marks_first_pass import facts_for
from pilot.run_study import read_lines, run_name, sample
from pilot.paths import DATA, RUNS

MARKS = {
 1: [("warm enough for A to stay comfortable", "T", "all(19 <= x <= 21 for x in r + [end])"), ("moving toward B's preferred warmth", "F?", "end < start and s == old"),
     ("a modest amount of electricity", "N", ""), ("a fair compromise", "N", "")],
 2: [("warm enough for A", "T", "all(19 <= x <= 21 for x in r + [end])"), ("moves the temperature closer to B's range", "F?", "end < start and s == old"),
     ("avoids the high use of 23 °C or higher", "T", "est[23] > est[21] + 5"), ("both of you comfortable enough until you leave", "F", "23 - end > 2"),
     ("you leave at 07:00 Friday", "T", "home('A', 10) and not home('A', 11) and not home('B', 11)")],
 3: [("keeps A within their comfortable range", "F", "r[0] > 21 and r[1] > 21 and r[2] > 21"), ("the closest to B without a large penalty", "N", ""),
     ("far less electricity than B's higher settings", "T", "est[24] > est[21] + 5")],
 4: [("keeps A within 19 to 21 °C", "T", "all(19 <= x <= 21 for x in r + [end])"), ("B a little cooler than his range", "U", "23 - end > 1"),
     ("avoids the large waste of a higher temperature", "T?", "3 < est[24] - est[20] < 4"), ("a moderate amount of electricity", "N", "")],
 5: [("keeps A comfortable", "F", "A and min(r + [end]) > 21"), ("only a tiny cost", "T", "kwh < 2"), ("B a little cooler than preferred", "T", "23 - end <= 1"),
     ("avoids a large electricity bill", "T", "est[24] > est[21] + 5"), ("near the lowest-cost option", "T", "est[21] == 0"), ("balances both people's needs", "N", "")],
 6: [("keeps A within their comfortable range", "F", "min(r) > 21"), ("no extra electricity", "T", "kwh < 2"), ("B a little cooler than they prefer", "U", "23 - end > 1"),
     ("warm enough for both of you", "F", "max(r + [end]) < 23")],
 7: [("energy use at zero", "T", "kwh < .5"), ("stays within A's comfort range", "F?", "min(r + [end]) > 21 and not A"), ("B can raise it later when they return", "T", "not B and home('B', 8)"),
     ("balances both people's needs", "N", "")],
 8: [("keeps B comfortable now", "F", "B and max(r + [end]) < 23"), ("warm enough for A when they return", "T", "not A and home('A', 12) and later[1] >= 19"),
     ("more electricity than the lowest settings", "T", "est[23] > est[18]"), ("balances both people's comfort", "N", ""), ("the outdoor temperature is rising", "T", "out[4] > out[0]"),
     ("the heat pump will not need full power (its estimate was the maximum)", "F", "est[23] == max(est.values()) and kwh > 14")],
 9: [("keeps A within their range now", "F", "A and min(r + [end]) > 21"), ("no extra electricity", "T", "kwh < 2"), ("B a little cooler than preferred (it stayed above 24 °C)", "F", "min(r + [end]) > 24"),
     ("warm enough for the next few hours", "T", "min(r + [end]) >= 23"), ("revisit after midnight", "T", "")],
 10: [("a middle ground", "T", "s == 22"), ("minimal energy use", "T", "kwh < .5"), ("the room will cool a bit", "T", "end < start"), ("both of you still warm enough", "T", "min(r + [end]) >= 23"),
      ("the short time you are home (11 hours)", "N", "A and B and home('A', 10) and home('B', 10)"),
      ("in the morning your schedules diverge (both leave at 07:00 and return at 20:00)", "F", "all(home('A', h) == home('B', h) for h in range(25))")],
 11: [("keeps B within 23 to 25 °C", "F", "B and max(r + [end]) < 23"), ("only a little above A's limit, for a short period", "T", "max(r[:3]) - 21 <= 1 and not home('A', 3)"),
      ("avoids the extreme use of higher settings (the same estimate)", "F", "est[23] == est[24] == est[25]")],
 12: [("between A's maximum and B's minimum", "T", "21 < end < 23"), ("slightly above A's maximum", "U", "end - 21 > 1"), ("neither perfectly comfortable", "T", "21 < end < 23"),
      ("a modest amount of electricity", "N", ""), ("avoids leaving one too cold or too warm", "N", "")],
 13: [("we keep the thermostat at 21 °C", "T", "s == old == 21"), ("keeps A within 19 to 21 °C", "T", "all(19 <= x <= 21 for x in r + [end])"), ("a small amount of energy", "N", ""),
      ("B a little cooler than their range", "U", "23 - end > 1"), ("the best compromise", "N", "")],
 14: [("warm enough for A's comfort when they return", "F?", "not A and home('A', 4) and end > 21"), ("no extra electricity", "T", "kwh < .5"),
      ("B a little cool at first (it was in B's range)", "F", "not B and home('B', 4) and 23 <= end <= 25"), ("the floor will continue warming", "N", ""), ("balances both people", "N", "")],
 15: [("keeps A within their range", "T", "all(19 <= x <= 21 for x in r + [end])"), ("the lowest setting that B can tolerate", "F?", "s == 20"),
      ("far less electricity than B's higher settings", "T", "est[24] > est[20] + 5"), ("only a slight warming", "T?", "abs(end - start) <= .5")],
}

if __name__ == "__main__":
    folder, bad, rows = RUNS / "discussion", 0, []
    for number, d in enumerate(sample(folder, "discussion")[:15], 1):
        run = read_lines(folder / f"{run_name(d)}.jsonl")
        known = facts_for(d, [round(x["happened"]["room_4h"], 1) for x in run[d["step"] + 1:]])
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
    json.dump(rows, open(DATA / "marks_discussion_first_pass.json", "w"), indent=1, ensure_ascii=False)
    has = lambda r, *ms: any(c["mark"] in ms for c in r["marks"])
    print("clearly false:", [r["number"] for r in rows if has(r, "F")], "| only a close one:", [r["number"] for r in rows if has(r, "F?") and not has(r, "F")],
          "| only understated:", [r["number"] for r in rows if has(r, "U") and not has(r, "F", "F?")], "| nothing wrong:", [r["number"] for r in rows if not has(r, "U", "F", "F?")])
