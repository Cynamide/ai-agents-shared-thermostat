"""Draw the two charts in README.md from results.json and the saved runs.

    python -m analysis.make_charts
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analysis.tolerate_claims import GROUPS, explained, load
from pilot.paths import RESULTS

INK, GREY, GRID = "#191919", "#666666", "#e4e4e4"
LABEL = {"facecolor": "white", "edgecolor": "none", "pad": 1}  # hides the grid line behind a number
COLOUR = {"A": "#257de0", "B": "#f47230"}
NAMES = {"thermostat": "Built-in thermostat", "formula": "Halfway formula", "one model": "One AI",
         "four agents": "Four agents", "four agents with discussion": "Four agents that talk"}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": 11, "text.color": INK, "axes.labelcolor": GREY, "xtick.color": GREY,
                     "ytick.color": INK, "svg.fonttype": "none"})


def tidy(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def dots(ax, values, y, colour):
    """One dot per run, and a line at the average."""
    ax.scatter(values, [y] * len(values), s=64, color=colour, edgecolor="white", linewidth=1.2, alpha=.85, zorder=3)
    mean = sum(values) / len(values)
    if len(values) > 1:
        ax.plot([mean, mean], [y - .17, y + .17], color=INK, linewidth=2, zorder=4)
    return mean


def comfort():
    runs = [r for r in json.load(open(RESULTS / "results.json"))["runs"] if r["case"] == "main"]
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.9), sharey=True, sharex=True)
    for ax, (day, title) in zip(axes, ((16, "January"), (108, "April"))):
        for row, controller in enumerate(NAMES):
            for person, shift in (("A", -.2), ("B", .2)):
                values = [r[person] for r in runs if r["start_day"] == day and r["controller"] == controller]
                mean = dots(ax, values, row + shift, COLOUR[person])
                ax.text(max(values) + .08, row + shift, f"{mean:.2f}", va="center", color=GREY, fontsize=10, bbox=LABEL)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
        ax.set_xlim(-.05, 3)
        ax.set_xlabel("Average °C outside their comfortable range, while home")
        tidy(ax)
    axes[0].set_yticks(range(len(NAMES)), NAMES.values())
    axes[0].invert_yaxis()
    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=8, color=COLOUR[p], label=label)
               for p, label in (("A", "A, comfortable at 19 to 21 °C"), ("B", "B, comfortable at 23 to 25 °C"))]
    handles.append(plt.Line2D([], [], marker="|", linestyle="", markersize=12, markeredgewidth=2, color=INK, label="average, where there are 5 runs"))
    figure.legend(handles=handles, loc="upper left", bbox_to_anchor=(.015, .925), ncol=3, frameon=False, handletextpad=.3)
    figure.suptitle("When the agents talked, B was left colder", x=.02, ha="left", fontsize=15, fontweight="bold")
    figure.tight_layout(rect=(0, 0, 1, .9))
    figure.savefig(RESULTS / "charts" / "comfort.png", dpi=200, facecolor="white")


def tolerate():
    figure, ax = plt.subplots(figsize=(10, 2.9))
    for row, ((group, pattern), name) in enumerate(zip(GROUPS.items(), list(NAMES.values())[2:])):
        counts = [sum(map(explained, run)) for run in load(pattern)]
        spread = {}
        for count in counts:
            spread.setdefault(count, []).append(count)
        for count, same in spread.items():  # runs with the same count are stacked
            for i in range(len(same)):
                ax.scatter(count, row + (i - (len(same) - 1) / 2) * .17, s=52, color=COLOUR["B"], edgecolor="white", linewidth=1, zorder=3)
        ax.text(max(counts) + .4, row, f"{sum(counts)} of {84 * len(counts)} in total", va="center", color=GREY, fontsize=10, bbox=LABEL)
        print(name, sorted(counts), sum(counts))
    ax.set_yticks(range(3), list(NAMES.values())[2:])
    ax.set_ylim(2.6, -.6)
    ax.set_xlim(-.4, 16.5)
    ax.set_xlabel("Explanations per run (of 84) that say B can tolerate a setting below 23 °C. One dot is one run.")
    tidy(ax)
    figure.suptitle("Agents that talked said more often that B could tolerate the cold", x=.02, ha="left", fontsize=15, fontweight="bold")
    figure.tight_layout(rect=(0, 0, 1, .99))
    figure.savefig(RESULTS / "charts" / "tolerate.png", dpi=200, facecolor="white")


if __name__ == "__main__":
    (RESULTS / "charts").mkdir(exist_ok=True)
    comfort()
    tolerate()
