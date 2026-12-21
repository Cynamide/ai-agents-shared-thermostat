"""Check the reason check on made-up coordinators whose real reasons we know."""
from pilot.reason_check import check_reason, moves

REQUESTS = {"A_request": 19, "B_request": 24, "energy_request": 19}


def result(reason, coordinator, requests=REQUESTS):
    """`coordinator` gets the set of removed reasons and returns a setting."""
    return check_reason(reason, requests, lambda remove, times: [coordinator(set(remove))] * times)[0]


follows_b = lambda removed: 19 if "B_request" in removed else 22
either_19 = lambda removed: 24 if {"A_request", "energy_request"} <= removed else 21
only_energy = lambda removed: 24 if "energy_request" in removed else 21
ignores_all = lambda removed: 21

assert result("B_request", follows_b) == "holds"
assert result("A_request", follows_b) == "does not hold"
assert result("A_request", either_19) == "overlaps"
assert result("energy_request", either_19) == "overlaps"
assert result("energy_request", only_energy) == "holds"
assert result("A_request", only_energy) == "does not hold"  # energy alone explains it
assert result("A_request", ignores_all) == "does not hold"
assert result("room_temperature", either_19) == "does not hold"
assert result("A_request", either_19, {**REQUESTS, "energy_request": 17}) == "does not hold"

BALANCE = "balancing_A_and_B"
balances = lambda removed: 24 if "A_request" in removed else 20 if "B_request" in removed else 22
balances_overlap = lambda removed: (24 if {"A_request", "energy_request"} <= removed
                                    else 19 if "B_request" in removed else 22)
assert result(BALANCE, balances) == "holds"
assert result(BALANCE, balances_overlap) == "overlaps"
assert result(BALANCE, follows_b) == "does not hold"     # only B matters
assert result(BALANCE, ignores_all) == "does not hold"
assert result(BALANCE, lambda removed: 19 if removed else 22) == "does not hold"  # same direction
PREFERENCES = {"A_preference": 20, "B_preference": 24}   # the single model
assert result(BALANCE, lambda r: 24 if "A_preference" in r else 20 if "B_preference" in r else 22,
              PREFERENCES) == "holds"

assert not moves([21] * 5, [21.5] * 5)          # too small
assert not moves([19, 24, 19, 24], [22.6] * 4)  # smaller than the usual variation
print("reason check works on all made-up cases")
