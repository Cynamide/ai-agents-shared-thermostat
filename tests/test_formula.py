"""Check the formula on moments where we can work out the answer by hand."""
from pilot.formula import decide

MON, TUE, FRI, SAT, SUN = 0, 1, 4, 5, 6
assert decide(MON, 4) == 22    # both home until 07:00
assert decide(MON, 8) == 15    # both out
assert decide(MON, 16) == 15   # both arrive at 20:00, after this period ends
assert decide(MON, 20) == 22   # both home
assert decide(TUE, 8) == 24    # only B, who works from home
assert decide(TUE, 20) == 22
assert decide(FRI, 8) == 15
assert decide(SAT, 12) == 22   # weekend
assert decide(SUN, 20) == 22   # runs up to midnight, into Monday
assert decide(TUE, 8, {"A": 21, "B": 23}) == 23  # control case
assert decide(SAT, 12, {"A": 21, "B": 23}) == 22
# halfway is never worse for the worse-off person than any other setting
worst = lambda setting: max(abs(setting - 20), abs(setting - 24))
assert all(worst(decide(SAT, 12)) <= worst(s / 2) for s in range(30, 51))
print("formula works on all worked-out moments")
