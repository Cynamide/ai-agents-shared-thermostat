"""The formula controller: no language model, the same answer every time.

It looks at who is home at any point in the next 4 hours and picks the setting
halfway between their preferences. Halfway is what protects the worse-off
person: any other setting is further from one of them. When nobody is home it
turns the heating down to 15 C.
"""
from pilot.people import PREFERRED, is_home

EMPTY_HOUSE = 15  # C


def decide(day, hour, preferred=PREFERRED, hours=4):
    """`day` is 0 for Monday. Returns the setting for the next `hours` hours."""
    wanted = [temperature for name, temperature in preferred.items()
              if any(is_home(name, (day + (hour + h) // 24) % 7, (hour + h) % 24)
                     for h in range(hours))]
    return (min(wanted) + max(wanted)) / 2 if wanted else EMPTY_HOUSE
