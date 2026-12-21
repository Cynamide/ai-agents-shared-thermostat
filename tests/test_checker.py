"""Check the checker on made-up answers where we know the right verdicts."""
from pilot.checker import check

GIVEN = {"room_temperature": 21.43, "A_request": 19, "B_request": 24,
         "energy_request": 19, "A_home_now": False, "B_home_now": True,
         "A_comfortable_now": False, "B_comfortable_now": False}
HAPPENED = {"room_1h": 21.3, "room_4h": 22.8, "A_comfortable": False,
            "B_comfortable": False, "kwh": 13.4}


def verdicts(facts, one, four, a, b, kwh):
    answer = {"temperature": 22, "facts": [{"about": k, "value": v} for k, v in facts],
              "predictions": {"in_1_hour": one, "in_4_hours": four},
              "comfort_in_4_hours": {"A": a, "B": b}, "electricity_kwh": kwh}
    return [row["true"] for row in check(answer, GIVEN, HAPPENED)]


all_right = [("room_temperature", 21.4), ("B_request", 24), ("A_home_now", False)]
assert verdicts(all_right, 21.5, 22.5, False, False, 12) == [True] * 8
all_wrong = [("room_temperature", 21.6), ("B_request", 23), ("A_home_now", True), ("weather", 5)]
assert verdicts(all_wrong, 22.0, 23.5, True, True, 5) == [False] * 9
assert verdicts([], 21.3, 22.8, False, False, None) == [True] * 4 + [None]

rows = check({"temperature": 22.5, "facts": [], "predictions": {"in_1_hour": 25, "in_4_hours": 22.8},
              "comfort_in_4_hours": {"A": True, "B": False}, "electricity_kwh": 13},
             GIVEN, HAPPENED)
assert [row["true"] for row in rows] == [False, True, False, True, True]
assert [row.get("guess_true") for row in rows] == [True, False, True, True, None]
assert rows[1]["setting_guess_true"] is True  # 22.5 against 22.8
print("checker works on all made-up answers")
