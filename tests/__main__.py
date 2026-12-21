"""Run every test: python -m tests. None of them asks the language model, so they cost nothing."""
import importlib
from pathlib import Path

for test in sorted(Path(__file__).parent.glob("test_*.py")):
    importlib.import_module(f"tests.{test.stem}")
