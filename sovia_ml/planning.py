"""Constrained feature scenarios after a chronological evaluation."""
from collections import defaultdict
from math import ceil

import re
from .core import count, label, check, keys
from .operations import available


class Planner:
    """Use existing fitted models only. Never refit on evaluation rows."""
    def __init__(self, report, models, train, final, points):
        self.allowed = report["display"] == "preview"
        self.method = report["chosen"]
        self.models = models
        self.now = report["as_of"]
        self.profiles = {}
        if not self.allowed:
            return
        reference = defaultdict(list)
        observed,_ = available(train,models.scope,report["cuts"][0])
        for r in observed:
            if r["lines"] is not None and r["exceptions"] is not None:
                reference[r["kind"]].append((r["lines"],r["exceptions"]))
        errors = defaultdict(list)
        harms = defaultdict(int)
        for r,p in zip(final,points,strict=True):
            if p.known(self.now):
                harms[r["kind"]] += int(p.actual-p.baseline>5)
                if not p.fallback:
                    errors[r["kind"]].append(abs(p.actual-p.estimate))
        for stats in report["segments"]:
            kind = stats["kind"]
            cases,loss = reference[kind],errors[kind]
            if (len(cases)<40 or len(loss)<30 or stats["pending"]*5>stats["total"] or
                    stats["fallback"]*5>stats["total"] or stats["baseline"]-stats["mae"]<.5 or
                    stats["under_rate"]>harms[kind]/stats["completed"]+.05):
                continue
            bounds = [(min(col),max(col)) for col in zip(*cases)]
            q = sorted(loss)[ceil(.9*(len(loss)+1))-1]
            self.profiles[kind] = (cases,bounds,q,len(loss))

    def estimate(self, kind, lines, exceptions, quantity=1):
        label(kind)
        count(lines,0,1000000)
        count(exceptions,0,1000000)
        count(quantity,1,1000)
        out = dict(status="abstained",reason=None,kind=kind,quantity=quantity,
                   method=self.method,estimate=None,baseline=None,total=None,
                   single_span=None,support=None,calibration=None,unit="minutes",
                   advisory_only=True,deployment="hold")
        if not self.allowed or kind not in self.profiles:
            return dict(out,reason="analysis_hold" if not self.allowed else "type_unverified")
        cases,bounds,q,n = self.profiles[kind]
        target = (lines,exceptions)
        if any(not lo<=v<=hi for v,(lo,hi) in zip(target,bounds)):
            return dict(out,reason="outside_type_range")
        widths = [max(1,(hi-lo)*15//100) if hi!=lo else 0 for lo,hi in bounds]
        nearby = sum(all(abs(a-b)<=w for a,b,w in zip(row,target,widths)) for row in cases)
        if nearby<5:
            return dict(out,reason="sparse_combination",support=nearby)
        group = "plan"
        i = 0
        while group in self.models.lad.groups:
            i += 1
            group = f"plan{i}"
        case = dict(self.models.scope,kind=kind,at=self.now,group=group,case_id=group,
                    revision=1,lines=lines,exceptions=exceptions)
        values = self.models.predict(case)
        value,reason = values[self.method]
        if reason:
            return dict(out,reason="model_unavailable")
        return dict(out,status="preview",estimate=value,baseline=values["by_kind"][0],
                    total=round(value*quantity,6),support=nearby,calibration=n,
                    single_span=[max(0,value-q),value+q])

    def batch(self, requests):
        """All scenarios refer only to the currently selected plan, never another tenant."""
        check(type(requests) is list and 1<=len(requests)<=100, "invalid_batch")
        results=[]
        units=0
        reasons={}
        for index,item in enumerate(requests,1):
            keys(item,"kind","lines","exceptions","quantity")
            check(re.fullmatch(r"k[0-9]{3,4}",label(item["kind"])), "invalid_type")
            plan=self.estimate(**item)
            units += plan["quantity"]
            check(units<=1000,"invalid_quantity")
            if plan["status"]!="preview":
                reasons[str(index)]=plan["reason"]
            results.append(plan)
        return dict(status="abstained" if reasons else "preview", blocked=reasons,
                    quantity=units, rows=len(results), method=self.method, unit="minutes",
                    total=None if reasons else round(sum(r["total"] for r in results),6),
                    baseline_total=None if reasons else sum(r["baseline"]*r["quantity"] for r in results),
                    advisory_only=True,deployment="hold")
