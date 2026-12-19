"""Estimate the electricity a thermostat setting will use over the next 4 hours.

    kWh = a * (setting - room) + b * (setting - outdoor) + c

but never below 0 (heating off) or above the heat pump's limit. The numbers are
fitted to measurements from days outside the test periods (measure_energy.py).
Run this file to fit them again and see the error on days held back.
"""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).parent
NUMBERS = HERE / "energy_estimate.json"


def estimate(setting, room, outdoor, numbers=None):
    a, b, c, limit = numbers if numbers is not None else json.loads(NUMBERS.read_text())
    return np.clip(a * (setting - room) + b * (setting - outdoor) + c, 0, limit)


if __name__ == "__main__":
    data = np.genfromtxt(HERE / "energy_measurements.csv", delimiter=",", names=True)
    fitting = data["step"] < 84  # first 14 days of each block; the last 7 are held back
    fit, held = data[fitting], data[~fitting]
    error = lambda rows, n: estimate(rows["setting"], rows["room"], rows["outdoor"], n) - rows["kwh"]
    numbers = least_squares(lambda n: error(fit, n), [6, 0.1, 0, 16], loss="soft_l1").x
    NUMBERS.write_text(json.dumps([round(n, 3) for n in numbers]))
    print("a, b, c, limit:", numbers.round(2))
    for hold, label in [(1, "setting changes every 4 hours"), (12, "setting held for 2 days")]:
        rows = held[held["hold"] == hold]
        total_error = error(rows, numbers).sum() / rows["kwh"].sum()
        print(f"held-back days, {label}: average use {rows['kwh'].mean():.2f} kWh per 4 hours, "
              f"average error {abs(error(rows, numbers)).mean():.2f}, total off by {total_error:+.0%}")
