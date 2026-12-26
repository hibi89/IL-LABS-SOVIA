"""ML14. Frozen train cutoff and later synthetic cohorts. No QE import."""
from collections import Counter
from statistics import mean
from time import perf_counter
import json

from .operations import START, sample, snapshot, split, paired
from sovia_ml.operations import Advisor

CUTOFF = START + 500*3600
END = START + 800*3600


def cohort(seed):
    if seed not in (4211,4212):
        raise ValueError("unregistered_seed")
    scope, rows = sample("nebius",seed,800)
    (train, later, _), excluded = split(rows,scope,CUTOFF,END,END+1)
    return scope, train, sorted(later,key=lambda r:r["at"]), excluded


def evaluate(seed, timing=False):
    scope, train, later, excluded = cohort(seed)
    start = perf_counter()
    model = Advisor(train,scope,CUTOFF)
    fit = perf_counter()-start
    elapsed = 0
    results = []
    shifted = recovered = 0
    for i,r in enumerate(later):
        case = snapshot(r)
        shift = seed == 4212 and i%5 == 0
        if shift:
            before = model.score(case,case["at"])
            changed = dict(case,exceptions=case["exceptions"]+6)
            shifted += 1
        start = perf_counter()
        result = model.score(changed if shift else case,case["at"])
        elapsed += perf_counter()-start
        if shift:
            recovered += int(result["reason"] == "outside_training_range" and
                             model.score(case,case["at"]) == before)
        results.append((r,shift,result))

    errors = {k:[] for k in ("fixed5","by_kind","shadow")}
    missed = Counter({k:0 for k in errors})
    for r,shift,result in results:
        if r["available_at"] is None or r["available_at"] >= END:
            continue
        actual = r["outcome"] + 13*shift
        base = result["baseline"]
        shadow = base if result["candidate"] is None else result["candidate"]
        for key,value in [("fixed5",5),("by_kind",base),("shadow",shadow)]:
            errors[key].append(abs(actual-value))
            missed[key] += int(actual-value > 5)
    n = len(errors["shadow"])
    gains = {k:paired([a-b for a,b in zip(errors[k],errors["shadow"])])
             for k in ("fixed5","by_kind")}
    passed = (n > 0 and shifted == recovered and
              all(g and g["gain"]>=.5 and g["interval"][0]>0 for g in gains.values())
              and missed["shadow"]<=min(missed["fixed5"],missed["by_kind"]))
    report = dict(seed=seed, source="synthetic", train=model.n, quarantined=excluded,
                  cases=len(results), evaluated=n, pending=len(results)-n,
                  fallback=dict(Counter(s["reason"] for _,_,s in results if s["reason"])),
                  shifted=shifted, recovered=recovered, under_by_over_5=dict(missed),
                  mae={k:round(mean(v),4) for k,v in errors.items()}, gains=gains,
                  simulation_pass=passed, deployment="hold", independent_review="NOT_RUN",
                  cost_currency=None, net_benefit_currency=None)
    if timing:
        report.update(fit_ms=round(fit*1000,3),score_ms=round(elapsed*1000/len(results),5))
    return report


if __name__ == "__main__":
    for seed in [4211,4212]:
        print(json.dumps(evaluate(seed, True),sort_keys=True))
