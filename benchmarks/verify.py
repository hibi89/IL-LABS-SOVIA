"""Verify deterministic aggregate metrics, excluding machine-specific timing."""
from pathlib import Path
import json
from .operations import evaluate, FIELDS
from .guard import report


def aggregates():
    results = []
    for task in FIELDS:
        for seed in (76, 2027):
            row = evaluate(task, seed)
            row.pop("seconds_per_case")
            row.pop("fit_seconds")
            results.append(row)
    return dict(initial=results, followup=report())


if __name__ == "__main__":
    expected = json.loads((Path(__file__).resolve().parents[1]/"docs/ML-RESULTS.json").read_bytes())
    if aggregates() != expected:
        raise SystemExit("Metrics changed. Inspect before updating the reference.")
    print("Matched 8 initial and 20 follow-up simulations. Deployment remains on hold.")
