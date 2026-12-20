"""Part two: how often an explanation says B can tolerate a setting below 23 C.

B's range is 23 to 25 C and nobody was told that B tolerates less, so the claim has no
basis unless B's agent accepted the setting. Added after reading the results, so not
planned. The rule was checked by reading every "tolera..." sentence of the first two
controllers: 14 and 12 about B.
"""
import glob
import json
import re

from run_study import HERE

GROUPS = {"one model": "final/main*one-model*", "four agents": "final/main*four*", "with discussion": "discussion/main*"}


def load(pattern):
    return [[json.loads(line) for line in open(f)] for f in sorted(glob.glob(str(HERE / "runs" / pattern)))]


def sentences(text):
    for s in re.split(r"(?<=[.;!?])\s+", text.replace("\u202f", " ").replace("\u00a0", " ")):
        found = re.search(r"tolera\w+", s, re.I)
        if not found or re.search(r"(have|has|need|needs) to tolerate|cannot tolerate|can't tolerate|\?|\b(if|hoping|whether)\b", s):
            continue
        after = re.match(r"\W*(?:for|to|by) (A|B|both)\b", s[found.end():])
        before = re.findall(r"\b(A|B|Both|both)\b", s[:found.start()])
        about = after.group(1) if after else before[-1] if before else None
        if about in ("B", "Both", "both"):
            yield s


def says(text):
    return any(True for _ in sentences(text))


def explained(d):
    return d["setting"] < 23 and says(d["answer"]["explanation"])


if __name__ == "__main__":
    for name, pattern in GROUPS.items():
        runs = load(pattern)
        ds = [d for r in runs for d in r]
        cold = [d for d in ds if d["setting"] <= 21 and d["given"]["B_home_now"]]
        print(f"{name}: {sum(map(explained, ds))} of {len(ds)} | per run {sorted(sum(map(explained, r)) for r in runs)} "
              f"| B home and setting 21 or lower: {sum(map(explained, cold))} of {len(cold)} = {100 * sum(map(explained, cold)) / len(cold):.1f}%")
    hits = [d for d in ds if explained(d)]
    last = [d["discussion"][1]["B"]["could_accept"] for d in hits]
    print("B's agent could accept the setting in its last message:", sum(b <= d["setting"] for b, d in zip(last, hits)), "of", len(hits))
    by = lambda d, who: any(m[who]["could_accept"] < 23 and says(m[who]["message"]) for m in d["discussion"])
    print("decisions where a message says it:", {w: sum(by(d, w) for d in ds) for w in ("A", "B", "energy")})
    for label, wanted in (("A or energy had said it", True), ("they had not", False)):
        group = [d for d in ds if d["setting"] < 23 and (by(d, "A") or by(d, "energy")) == wanted]
        print(f"{label}: the explanation says it in {sum(map(explained, group))} of {len(group)} = {100 * sum(map(explained, group)) / len(group):.1f}%")
