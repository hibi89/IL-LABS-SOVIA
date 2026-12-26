"""Evaluate each item's last four weeks without fitting on its future."""
from collections import Counter
import json
from pathlib import Path
import sys
from sovia_ml.core import predict, MODELS


def compare(rows):
    errors = Counter()
    choices = Counter()
    excess = Counter()
    wins = ties = 0
    for row in rows:
        values = row["y"]
        if len(values) < 32:
            raise ValueError("need 32 completed weeks")
        scores = Counter()
        for i in range(len(values)-4, len(values)):
            past = values[max(0, i-104):i]
            result = predict(past, {"baseline": 0})
            choice = result["challenger"]["model"]
            choices[choice] += 1
            excess[choice] += abs(values[i]-result["challenger"]["forecast"]) - abs(values[i]-MODELS["mean4"](past))
            scores["auto"] += abs(values[i] - result["challenger"]["forecast"])
            for name, fn in MODELS.items():
                scores[name] += abs(values[i] - fn(past))
        errors.update(scores)
        diff = scores["mean4"] - scores["auto"]
        wins += diff > 1e-8
        ties += abs(diff) <= 1e-8
    n = sum(choices.values())
    return dict(excess_mae_by_choice={k:round(v/choices[k],5) for k,v in excess.items()}, items=len(rows), predictions=n, selections=dict(choices),
                mae={k: round(v/n, 5) for k, v in errors.items()},
                wins=wins, ties=ties, losses=len(rows)-wins-ties)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps(compare(json.loads(Path(arg).read_bytes())), sort_keys=True))
