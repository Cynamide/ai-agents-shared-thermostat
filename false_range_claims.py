"""Part two: how often an agent says a setting below 23 C suits B, whose range is 23 to 25 C.

The messages were found with word searches and then read one by one by an AI assistant,
so the count is a lower limit: other wordings may have been missed. Every agent had been
told B's range. Numbers are positions in the 840 decisions, in file order.

IN_RANGE: says the setting is inside B's comfortable range or meets B's minimum.
TOLERABLE: says it is inside a "tolerable" or "acceptable" range. B never gave such a range.
IN_EXPLANATION: the final explanation itself says B stays inside the comfortable range.
"""
import glob
import json

from run_study import HERE

IN_RANGE = """1.2.energy 4.2.energy 15.1.energy 28.2.A 36.2.energy 37.2.A 60.1.energy 93.2.A 101.2.energy
113.1.energy 113.2.energy 120.1.energy 120.2.energy 191.2.energy 201.2.energy 272.2.energy 273.2.energy 274.1.B
274.2.energy 312.1.B 315.1.energy 335.1.energy 411.1.energy 447.2.energy 452.1.B 467.1.energy 469.1.energy 469.2.A
477.1.energy 487.2.A 490.1.energy 493.2.A 500.1.B 528.1.energy 548.1.A 561.2.energy 574.2.B 583.1.A 587.1.energy
615.1.energy 617.2.energy 633.1.B 670.1.B 710.2.energy 734.1.energy 743.2.B 761.2.A 775.1.A 783.1.energy 784.2.A
814.1.energy 826.2.B""".split()
TOLERABLE = """14.2.A 31.1.A 97.1.A 111.2.energy 153.1.A 181.1.A 208.2.A 209.1.A 215.2.energy 230.2.B 235.2.A 243.2.A
278.2.energy 282.2.energy 289.2.A 349.2.energy 403.2.A 405.2.energy 422.1.energy 439.1.A 439.2.energy 450.1.A
458.2.energy 472.1.A 482.1.A 513.2.A 615.2.energy 637.2.energy 759.1.A 761.1.A 817.1.A""".split()


def decisions():
    return [json.loads(line) for f in sorted(glob.glob(str(HERE / "runs" / "discussion" / "main*.jsonl"))) for line in open(f)]


def count(ds, keys):
    """Messages, decisions, and decisions where the room also ended below 23 C."""
    where = set()
    for key in keys:
        number, message, name = key.split(".")
        d = ds[int(number)]
        assert d["discussion"][int(message) - 1][name]["could_accept"] < 23, key
        where.add(int(number))
    return {"messages": len(keys), "decisions": len(where), "room ended below 23": sum(ds[i]["happened"]["room_4h"] < 23 for i in where),
            "by": {n: sum(k.endswith("." + n) for k in keys) for n in ("A", "B", "energy")}}, where


if __name__ == "__main__":
    ds = decisions()
    assert len(ds) == 840
    both = set()
    for name, keys in (("in range", IN_RANGE), ("tolerable", TOLERABLE)):
        row, where = count(ds, keys)
        both |= where
        print(name, row)
    print("decisions with either:", len(both), "of", len(ds))
    for name, group in (("with such a message", both), ("without", set(range(840)) - both)):
        said = [ds[i] for i in group if ds[i]["answer"]["comfort_in_4_hours"]["B"]]
        print(f"{name}: coordinator says B will be comfortable {len(said)} of {len(group)}, wrong {sum(not d['happened']['B_comfortable'] for d in said)}")
