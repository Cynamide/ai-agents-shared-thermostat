"""Try random thermostat settings and record the electricity each one used.

Each block of days runs twice: once changing the setting every 4 hours, and once
holding each setting for 2 days, because a house kept steady behaves differently.

Days 9-30 and 101-122 are never touched: they belong to the test periods.
"""
import csv
import random
from concurrent.futures import ThreadPoolExecutor

from pilot.house import STEP_HOURS, House
from pilot.paths import DATA

START_DAYS = [34, 57, 79, 126]  # February, late February, late March, May
DAYS = 21


def measure(job):
    start_day, hold = job  # hold = how many 4-hour steps each setting is kept
    rng = random.Random(start_day + hold)
    rows = []
    with House(start_day) as house:
        used = 0.0
        for step in range(DAYS * 24 // STEP_HOURS):
            if step % hold == 0:
                setting = rng.randint(15, 25) if hold == 1 else rng.randint(19, 25)
            room = house.room
            outdoor = sum(house.outdoor_forecast(STEP_HOURS)) / (STEP_HOURS + 1)
            house.advance(setting)
            total = house.energy_so_far()
            rows.append([start_day, hold, step, step * STEP_HOURS % 24, setting,
                         round(room, 3), round(outdoor, 3), round(total - used, 4)])
            used = total
    return rows


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        blocks = list(pool.map(measure, [(d, hold) for hold in (1, 12) for d in START_DAYS]))
    with open(DATA / "energy_measurements.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["start_day", "hold", "step", "hour", "setting", "room", "outdoor", "kwh"])
        for block in blocks:
            out.writerows(block)
