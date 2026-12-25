"""Deterministic test regimes, not adoption evidence."""
import json
from random import Random
from .compare import compare


def cases():
    rng = Random(76)
    rows = []
    for i in range(60):
        pattern = ([10, 40, 15, 60], [35]*4, [5, 7, 5, 6])[i % 3]
        values = [max(0, pattern[t % 4] + rng.randint(-4, 4) +
                      (20 if i % 3 == 2 and t >= 48 else 0)) for t in range(52)]
        rows.append({"y": values})
    return rows


if __name__ == "__main__":
    print(json.dumps(compare(cases()), sort_keys=True))

