"""Synthetic grouped, chronological evaluations. Never a production release gate."""
from collections import defaultdict
from random import Random
from statistics import mean
from math import exp
from time import perf_counter
import json

from sovia_ml.core import check
from sovia_ml.operations import Advisor, FIELDS, scope_of, validate_case, validate_scope

START = 1767225600


def sample(task, seed=76, n=500):
    rng = Random(seed)
    scope = dict(org="demo", policy="p1", source="synthetic", task=task)
    records = []
    for i in range(n):
        when = START + i*3600
        kind = rng.choice(["standard", "special"])
        extra = int(kind == "special")
        if task == "nebius":
            a,b = rng.randint(1,30),rng.randint(0,5)
            y = max(1,round(1 + 3*extra + a*0.47 + b*2.1 + rng.gauss(0, 1.6)))
        else:
            if task == "machine-age":
                a,b = rng.randint(0,20),rng.randint(1,150)
                z = (7*a + 22*extra - b - 14)/14
            elif task == "traceback":
                a,b = rng.randint(1,6),rng.randint(0,4)
                z = a*0.8 + b*1.2 - 7
            else:
                a,b = rng.randint(1,8),rng.randint(0,3)
                z = a*0.4 + b*1.3 - 5.5
            y = int(rng.random() < 1/(1+exp(-z)))
        pending = rng.random() < 0.05
        row = dict(scope, case_id=f"c{i}", group=f"g{i}", at=when, revision=1, kind=kind,
                   outcome=None if pending else y,
                   available_at=None if pending else when+rng.randint(90, 14400))
        row.update(zip(FIELDS[task], (a,b)))
        records.append(row)
    # A retry in each boundary is deliberately quarantined by the splitter.
    for j in (n*3//5,n*4//5):
        r = records[j-1].copy()
        r.update(at=records[j]["at"]+5, revision=2, available_at=None, outcome=None)
        records.append(r)
    return scope, records


def snapshot(row):
    return {k:v for k,v in row.items() if k not in ("outcome","available_at")}


def split(rows, scope, tune, test, end):
    validate_scope(scope)
    check(tune < test < end, "invalid_cutoffs")
    groups = defaultdict(list)
    for r in rows:
        if scope_of(r) == scope_of(scope):
            validate_case(r, scope["task"], True)
            if r["at"] < end:
                groups[r["group"]].append(r)
    partitions = [[],[],[]]
    crosses = 0
    for events in groups.values():
        index = {int(r["at"] >= tune)+int(r["at"] >= test) for r in events}
        if len(index) != 1:
            crosses += 1
            continue
        row = min(events,key=lambda r:(r["at"],r["case_id"],r["revision"]))
        partitions[index.pop()].append(row)
    return partitions, crosses


def err(y, flag):
    return 3*int(y == 1 and not flag) + int(y == 0 and flag)


def paired(deltas):
    # Each item is already one independent group after split and deduplication.
    rng = Random(101)
    if not deltas:
        return None
    samples = sorted(sum(rng.choices(deltas,k=len(deltas)))/len(deltas) for _ in range(1000))
    return dict(gain=round(mean(deltas),4), interval=[round(samples[24],4),round(samples[974],4)])


def confusion(pairs):
    pos = sum(y for y,_ in pairs)
    neg = len(pairs)-pos
    missed = sum(y and not flag for y,flag in pairs)
    false = sum(not y and flag for y,flag in pairs)
    return dict(missed=missed, false_alarms=false, fnr=missed/pos if pos else None,
                fpr=false/neg if neg else None)


def evaluate(task, seed):
    scope, rows = sample(task,seed)
    tune,test,end = (START+n*3600 for n in [300,400,500])
    (train,dev,final),crossed = split(rows,scope,tune,test,end)
    before = perf_counter()
    model = Advisor(train,scope,tune)
    fit_seconds = perf_counter()-before
    def score(batch, until):
        pairs = []
        for row in batch:
            if row["available_at"] is not None and row["available_at"] < until:
                pairs.append((row, model.score(snapshot(row), row["at"])))
        return pairs
    tuned = score(dev,test)
    start = perf_counter()
    pairs = score(final,end)
    elapsed = perf_counter()-start
    out = dict(seed=seed, task=task, fit_seconds=round(fit_seconds,6), train=model.n, tune=len(tuned), evaluated=len(pairs),
               quarantined=crossed, pending=len(final)-len(pairs), pending_rate=(len(final)-len(pairs))/len(final),
               fallback=sum(s["reason"] is not None for _,s in pairs), deployment="hold",
               net_benefit_currency=None, seconds_per_case=round(elapsed/len(pairs),7))
    out["fallback_rate"] = out["fallback"]/len(pairs)
    def candidate(s):
        return s["candidate"] if s["candidate"] is not None else s["baseline"]
    if task == "nebius":
        loss = {}
        for name, fn in [("fixed5",lambda s:5),("by_kind",lambda s:s["baseline"]),("lad",candidate)]:
            loss[name] = [abs(fn(s)-r["outcome"]) for r,s in pairs]
        out["mae"] = {k:round(mean(v),4) for k,v in loss.items()}
        gains = {k:paired([a-b for a,b in zip(loss[k],loss["lad"])]) for k in ["fixed5","by_kind"]}
        out["vs"] = gains
        out["simulation_pass"] = all(v["gain"] >= .5 and v["interval"][0] > 0 for v in gains.values())
        out["by_kind_mae"] = {k:round(mean(abs(candidate(s)-r["outcome"]) for r,s in pairs if r["kind"]==k),4)
                              for k in model.kinds if any(r["kind"]==k for r,_ in pairs)}
    elif task == "machine-age":
        def flag(s,t):
            return s["baseline"] if s["candidate"] is None else int(s["candidate"] >= t)
        threshold = min([.15,.25,.35,.5,.65],
                        key=lambda t:sum(err(r["outcome"],flag(s,t)) for r,s in tuned))
        base = [(r["outcome"],s["baseline"]) for r,s in pairs]
        challenger = [(r["outcome"],flag(s,threshold)) for r,s in pairs]
        gains = paired([err(*b)-err(*c) for b,c in zip(base,challenger)])
        out.update(threshold=threshold,rule=confusion(base),candidate=confusion(challenger),vs=gains)
        out["by_kind_loss"] = {k:round(mean(err(r["outcome"],flag(s,threshold)) for r,s in pairs if r["kind"]==k),4)
                               for k in model.kinds if any(r["kind"]==k for r,_ in pairs)}
        out["simulation_pass"] = (gains["gain"] >= .05 and gains["interval"][0] > 0 and
            all(out["candidate"][k] is not None and out["candidate"][k] <= out["rule"][k]+.05 for k in ("fnr","fpr")))
    else:
        # Rank without observing any final outcome. Pending slots still consume budget.
        pool = [(snapshot(r),model.score(snapshot(r),r["at"])) for r in final]
        baseline = sorted(pool,key=lambda p:p[0]["at"])
        ordered = rank(baseline,10)
        truth = {r["group"]:r["outcome"] for r,_ in pairs}
        out["top10"] = {}
        for name, seq in [("original",baseline[:10]),("model",ordered)]:
            labels = [truth.get(r["group"]) for r,_ in seq]
            out["top10"][name] = dict(found=labels.count(1),unknown=labels.count(None))
    drift = snapshot(final[0])
    drift[FIELDS[task][0]] = 999999
    out["drift_reason"] = model.score(drift,drift["at"])["reason"]
    return out


def rank(items, budget):
    """Preserve unscored positions. Caller supplies only discretionary candidates."""
    check(type(budget) is int and budget >= 0, "invalid_budget")
    known = sorted((p for p in items if p[1]["candidate"] is not None),
                   key=lambda p:-p[1]["candidate"])
    it = iter(known)
    return [p if p[1]["candidate"] is None else next(it) for p in items][:budget]


if __name__ == "__main__":
    for task in FIELDS:
        for seed in [76,2027]:
            print(json.dumps(evaluate(task, seed),sort_keys=True))
