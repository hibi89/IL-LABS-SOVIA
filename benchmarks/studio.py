"""Frozen model-selection evaluation. Output contains aggregate synthetic results."""
from collections import Counter
from statistics import fmean
import json
import sys

from sovia_ml.studio import analyze_csv
from sovia_ml.practice import MODES, example, END


def evaluate(mode, start, n):
    outcomes = []
    for seed in range(start,start+n):
        report = analyze_csv(example(mode,seed),END)
        trial = report["evaluation"][report["chosen"]]
        outcomes.append(dict(seed=seed,choice=report["chosen"],preview=report["display"]=="preview",
                             reasons=report["issues"],status=report["feedback"]["status"],
                             mae=trial["mae"],pending=trial["pending"],under=trial["under"],
                             base=report["evaluation"]["by_kind"]["mae"]))
    preview = sum(r["preview"] for r in outcomes)
    return dict(mode=mode,n=n,first_seed=start,preview=preview,
                selected=Counter(r["choice"] for r in outcomes),
                feedback=Counter(r["status"] for r in outcomes),
                reasons=Counter(issue for r in outcomes for issue in r["reasons"]),
                mean_mae=round(fmean(r["mae"] for r in outcomes),5),
                mean_base=round(fmean(r["base"] for r in outcomes),5),
                meets_plan=preview>=n*.8 if mode in ("linear","nonlinear") else not preview)


if __name__ == "__main__":
    start,n = (10100,20) if "--confirm" in sys.argv else (9100,10)
    for mode in MODES:
        print(json.dumps(evaluate(mode,start,n),sort_keys=True),flush=True)
