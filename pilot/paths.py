"""Where the study keeps its files, so every script finds them from any folder."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"        # every decision of every run
DATA = ROOT / "data"        # energy measurements, sunshine and the marked explanations
RESULTS = ROOT / "results"  # results.json and the charts
