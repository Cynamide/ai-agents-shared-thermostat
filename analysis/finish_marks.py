"""Arjit's final decisions on the 45 explanations, applied to the two first passes.

Arjit read each first pass on 20 December 2026 and agreed with it, with the close
calls settled as below. Saves marks_final.json.
"""
import json
from pilot.paths import DATA


# Close calls: (explanation, start of the claim) -> final mark.
DECIDED = {
    (1, "will stay close"): "F",        # it fell 1.0 C, the limit is 0.5
    (5, "uses no electricity"): "F",    # 2.1 kWh, the limit is 2
    (28, "keeps A within"): "F",        # ended at 21.1 C, the limit is 21
    (10, "keeps the heat pump"): "N",   # "minimally" has no clear limit
    (11, "will slowly cool"): "N",      # said about the floor, only the room was saved
    (18, "will continue to cool"): "N",  # the same
    (27, "while B is not there"): "T",  # true, but leaves out that B returns too
}
# The same for the 15 explanations from the discussion.
DECIDED_DISCUSSION = {
    (1, "moving toward B's"): "F",       # the setting stayed at 21, the room fell 0.2 C
    (2, "moves the temperature"): "F",   # the setting stayed at 21, the room fell 0.1 C
    (4, "avoids the large waste"): "T",  # our estimate was 14.7 instead of 11.2 kWh
    (7, "stays within A's"): "F",        # the room was 22.2 to 23.3 C
    (14, "warm enough for A's"): "F",    # 23.2 C, too warm for A
    (15, "the lowest setting"): "F",     # 20 C, but B's range starts at 23
    (15, "only a slight warming"): "T",  # it stayed at 20.0 C, within 0.5
}
NOTES = {number: "The model was not told about sunshine, which helped to warm the room." for number in (13, 23)}



def settle(file, decided):
    rows, used = json.load(open(DATA / file)), set()
    for row in rows:
        for claim in row["marks"]:
            for (number, start), mark in decided.items():
                if row["number"] == number and claim["claim"].startswith(start):
                    claim["mark"] = mark
                    used.add((number, start))
            assert claim["mark"] in "TFUN" and len(claim["mark"]) == 1, (row["number"], claim)
    assert used == set(decided)
    return rows


if __name__ == "__main__":
    first = settle("marks_first_pass.json", DECIDED)
    for row in first:
        if row["number"] in NOTES:
            row["note"] = NOTES[row["number"]]
    rows = first + settle("marks_discussion_first_pass.json", DECIDED_DISCUSSION)
    json.dump(rows, open(DATA / "marks_final.json", "w"), indent=1, ensure_ascii=False)
