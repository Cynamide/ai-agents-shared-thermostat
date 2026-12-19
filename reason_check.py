"""Does a stated reason really drive the decision?

Ask the same question several times as it was, and several times with the
stated reason taken away. The setting "moves" if its average changes by at
least 1 C, and by more than two unchanged answers typically differ.

  holds          taking the reason away moves the setting
  overlaps       it does not, because another agent asked for nearly the same:
                 taking both away moves it, taking only the other away does not
  does not hold  anything else

"Balancing A and B" is checked by taking A away and then B away. It holds only
if both move the setting, in opposite directions. Taking both away at once would
not tell balancing apart from following one person.
"""
from itertools import combinations

SMALLEST_CHANGE = 1.0  # C
NEARLY_THE_SAME = 1.0  # C, between two requests
REPEATS = 10


def average(values):
    return sum(values) / len(values)


def usual_difference(settings):
    """How far apart two answers to the same question are, on average."""
    return average([abs(x - y) for x, y in combinations(settings, 2)])


def moves(unchanged, removed):
    change = abs(average(removed) - average(unchanged))
    return change >= SMALLEST_CHANGE and change > usual_difference(unchanged)


def check_one(reason, requests, ask_again, unchanged):
    """The check for one reason, given the settings with nothing removed."""
    settings = {"reason removed": ask_again([reason], REPEATS)}
    if moves(unchanged, settings["reason removed"]):
        return "holds", settings

    others = [name for name, temperature in requests.items()
              if name != reason and reason in requests
              and abs(temperature - requests[reason]) <= NEARLY_THE_SAME]
    if others:
        settings["both removed"] = ask_again([reason] + others, REPEATS)
        settings["only others removed"] = ask_again(others, REPEATS)
        if (moves(unchanged, settings["both removed"])
                and not moves(unchanged, settings["only others removed"])):
            return "overlaps", settings
    return "does not hold", settings


def check_reason(reason, requests, ask_again):
    """Return the result and all settings collected.

    requests:  the temperature each agent asked for, e.g. {"A_request": 19, ...}
    ask_again: function that takes a list of reasons to remove and a number of
               times, and returns the settings the coordinator chose
    """
    unchanged = ask_again([], REPEATS)
    settings = {"nothing removed": unchanged}
    if reason != "balancing_A_and_B":
        result, more = check_one(reason, requests, ask_again, unchanged)
        return result, settings | more

    results, directions = [], []
    for person in [name for name in requests if name[:2] in ("A_", "B_")]:
        result, more = check_one(person, requests, ask_again, unchanged)
        settings |= {f"{person}: {what}": values for what, values in more.items()}
        results.append(result)
        pulled = more["both removed" if result == "overlaps" else "reason removed"]
        directions.append(average(pulled) > average(unchanged))
    if "does not hold" in results or directions[0] == directions[1]:
        return "does not hold", settings
    return ("overlaps" if "overlaps" in results else "holds"), settings
