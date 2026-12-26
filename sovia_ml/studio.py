"""Time-separated candidate selection and post-selection checks for review duration."""
from collections import Counter
from statistics import fmean
from math import isfinite

from .core import check, count
from .operations import Advisor, SCOPE, MAX_TIME, available
from .intake import verified_rows
from .forest import MedianForest
from .planning import Planner
from .feedback import Point, monitor, interval, safeguards

METHODS = ("fixed5","by_kind","lad","forest")
CANDIDATES = METHODS[2:]
REFERENCES = METHODS[:2]


def point_scope(scope, name):
    return (scope["org"],scope["policy"],scope["source"],"review",name)


def snapshot(row):
    return {k:v for k,v in row.items() if k not in ("available_at","outcome")}


def partition(rows, as_of, cuts=None):
    count(as_of,1,MAX_TIME)
    visible = [r for r in rows if r["at"] < as_of]
    check(len(visible)>=240,"need_240")
    if cuts is None:
        start = visible[len(visible)//2]["at"]
        test = visible[len(visible)*7//10]["at"]
    else:
        check(type(cuts) in (list,tuple) and len(cuts)==2,"invalid_cuts")
        start,test = (count(t,1,MAX_TIME) for t in cuts)
    check(start < test < as_of,"invalid_cuts")
    train = [r for r in visible if r["at"]<start]
    dev = [r for r in visible if start<=r["at"]<test]
    final = [r for r in visible if r["at"]>=test]
    check(len(train)>=80 and min(len(dev),len(final))>=40,"split_too_small")
    return (start,test),train,dev,final


class ReviewModels:
    def __init__(self, rows, scope, cutoff):
        self.scope = scope
        self.lad = Advisor(rows,scope,cutoff)
        observed,_ = available(rows,scope,cutoff)
        self.complete = len(observed)
        train = [r for r in observed if r["kind"] in self.lad.kinds and
                 r["lines"] is not None and r["exceptions"] is not None]
        self.forest = None
        if self.lad.reason is None:
            try:
                self.forest = MedianForest([self.lad.vector(r) for r in train],
                                           [r["outcome"] for r in train])
            except (ArithmeticError,ValueError,RuntimeError):
                pass

    def predict(self, case):
        # The feature-only contract rejects any leaked labels.
        result = self.lad.score(case,case["at"])
        base = result["baseline"]
        reason = result["reason"]
        values = {"by_kind":(base,None), "fixed5":(5,None),
                  "lad":(base if reason else result["candidate"],reason)}
        if reason or self.forest is None:
            values["forest"] = (base,reason or "fit_failed")
        else:
            try:
                v = self.forest.score(self.lad.vector(case))
                if not isfinite(v) or not 0 <= v <= 1000000:
                    raise ValueError("invalid_forest")
                values["forest"] = (round(v,6),None)
            except (ArithmeticError,ValueError,RuntimeError,TypeError):
                values["forest"] = (base,"model_failure")
        return values

    def batch(self, rows):
        predictions = [self.predict(snapshot(r)) for r in rows]
        results = {}
        for name in METHODS:
            points, errors = [], Counter()
            for r,estimates in zip(rows,predictions):
                value,reason = estimates[name]
                if reason:
                    errors[reason] += 1
                points.append(Point(point_scope(self.scope,name),r["group"],r["at"],
                                    value,estimates["by_kind"][0],r["outcome"],r["available_at"],bool(reason)))
            results[name] = (points,dict(errors))
        return results


def metrics(points, cutoff):
    ready = [p for p in points if p.known(cutoff)]
    errors = [p.actual-p.estimate for p in ready]
    under = sum(d>5 for d in errors)
    return dict(total=len(points), completed=len(ready), pending=len(points)-len(ready),
                mae=fmean(map(abs,errors)) if errors else None,
                bias=fmean(errors) if errors else None,
                mean_estimate=fmean(p.estimate for p in ready) if ready else None,
                mean_actual=fmean(p.actual for p in ready) if ready else None,
                under=under, under_rate=under/len(ready) if ready else None,
                fallback=sum(p.fallback for p in points))


def ratings(batch, cutoff):
    return {k:dict(metrics(points,cutoff),reasons=reasons)
            for k,(points,reasons) in batch.items()}


def usable(m):
    return m["completed"]>=32 and max(m["pending"],m["fallback"])*5 <= m["total"]


def choose(dev):
    eligible = [k for k in CANDIDATES if usable(dev[k]) and
                all(dev[ref]["mae"]-dev[k]["mae"] >= .5 for ref in REFERENCES)
                and dev[k]["under_rate"] <= dev["by_kind"]["under_rate"]+.05]
    return min(eligible,key=lambda k:dev[k]["mae"]) if eligible else "by_kind"


def compare(base, trial, cutoff):
    gains = [abs(b.actual-b.estimate)-abs(p.actual-p.estimate)
             for b,p in zip(base,trial,strict=True) if p.known(cutoff)]
    return dict(gain=fmean(gains) if gains else None,
                interval=interval(gains) if len(gains)>=32 else None)


def timeline(points, cutoff):
    n = len(points)
    buckets = []
    for i in range(12):
        part = points[n*i//12:n*(i+1)//12]
        m = metrics(part,cutoff)
        base = [abs(p.actual-p.baseline) for p in part if p.known(cutoff)]
        buckets.append(dict(start=part[0].at, end=part[-1].at, completed=m["completed"],
                            pending=m["pending"],under=m["under"],mae=m["mae"],
                            baseline=fmean(base) if base else None))
    return buckets


def segments(rows, points, cutoff):
    groups = {}
    for row,p in zip(rows,points,strict=True):
        groups.setdefault(row["kind"],[]).append(p)
    out = []
    for k,ps in groups.items():
        m = metrics(ps,cutoff)
        baseline = [abs(p.actual-p.baseline) for p in ps if p.known(cutoff)]
        base_mae = fmean(baseline) if baseline else None
        worse = m["completed"]>=30 and m["mae"]>base_mae+1
        out.append(dict(kind=k,baseline=base_mae,worse=worse,**m))
    return sorted(out,key=lambda r:(not r["worse"],-r["total"],r["kind"]))


def session(raw, as_of, cuts=None, *, receipts=None):
    rows,declared,match = verified_rows(raw,as_of,receipts)
    (start,test),train,dev,final = partition(rows,as_of,cuts)
    scope = {k:train[0][k] for k in SCOPE}
    models = ReviewModels(train,scope,start)
    d = models.batch(dev)
    development = ratings(d,test)
    chosen = choose(development)
    # No selection, fitting, or threshold updates below this line.
    f = models.batch(final)
    evaluation = ratings(f,as_of)
    points = f[chosen][0]
    fit_status = models.lad.reason
    m = evaluation[chosen]
    feedback = monitor(d[chosen][0]+points,test,as_of)
    gains = {ref:compare(f[ref][0],points,as_of) for ref in REFERENCES}
    kinds = segments(final,points,as_of)
    guards = safeguards(d[chosen][0],points,test,as_of,kinds)
    issues = guards["reasons"].copy()
    if fit_status or models.lad.n < 40:
        issues.append("fit_unavailable")
    if (len(train)-models.complete)*5>len(train):
        issues.append("train_incomplete")
    if not usable(development["by_kind"]):
        issues.append("dev_incomplete")
    if chosen not in CANDIDATES:
        issues.append("retain_baseline")
    if not usable(m):
        issues.append("evaluation_incomplete")
    if feedback["status"] != "no_alert":
        issues.extend(feedback["reasons"])
    if chosen in CANDIDATES:
        if any(not v["interval"] or v["gain"]<.5 or v["interval"][0]<=0 for v in gains.values()):
            issues.append("unproven_gain")
        if m["completed"] and any(m["under_rate"]>evaluation[k]["under_rate"]+.05 for k in REFERENCES):
            issues.append("under_risk")
        if any(k["worse"] for k in kinds):
            issues.append("subgroup_loss")
    # Descriptive, as-of mean only. Never used to score or select a method.
    actuals = [r["outcome"] for r in train+dev+final
               if r["available_at"] is not None and r["available_at"] < as_of]
    history = dict(complete=len(actuals),mean=fmean(actuals) if actuals else None)
    report = dict(history=history,schema="il.review/1",version="1.3.0",source=scope["source"] if declared else "unspecified",
                as_of=as_of,start=train[0]["at"],last=final[-1]["at"],cuts=[start,test],
                rows=len(train)+len(dev)+len(final),excluded_future=len(rows)-len(train)-len(dev)-len(final),
                train=dict(total=len(train),completed=models.complete,fit=models.lad.n,reason=fit_status),
                development=development,evaluation=evaluation,chosen=chosen,comparisons=gains,
                feedback=feedback,safeguards=guards,issues=issues,display="hold" if issues else "preview",
                timeline=timeline(points,as_of),segments=kinds,advisory_only=True,
                deployment="hold",independent_review="NOT_RUN",net_benefit=None)

    if match is not None:
        report["receipts"]=match
    return report, Planner(report,models,train,final,points)


def analyze_csv(raw, as_of, cuts=None, *, receipts=None):
    return session(raw,as_of,cuts,receipts=receipts)[0]
