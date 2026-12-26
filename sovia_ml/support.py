"""Optional research comparison. The application enables it only for the built-in example."""
from math import fsum
from .core import check
from .intake import csv_rows
from .practice import example
from .studio import partition


def practice_case():
    return example("linear",5502)


class SelectionEvidence:
    """Keep the existing decision; never fit on selection or evaluation data."""
    def __init__(self, report, planner, raw):
        check(report["source"]=="synthetic","practice_only")
        self.planner=planner
        self.neighbors={}
        if not planner.allowed:
            return
        _,_,selection,_=partition(csv_rows(raw)[0],report["as_of"],report["cuts"])
        forecasts=planner.models.batch(selection)[planner.method][0]
        for row,p in zip(selection,forecasts,strict=True):
            if p.fallback or not p.known(report["cuts"][1]):
                continue
            if row["lines"] is None or row["exceptions"] is None:
                continue
            error=abs(p.actual-p.estimate)
            self.neighbors.setdefault(row["kind"],[]).append(
                (row["lines"],row["exceptions"],error,abs(p.actual-p.baseline)-error)
            )

    def supplement(self,item,plan):
        if plan["reason"]!="sparse_combination" or plan["support"] not in (3,4):
            return None
        kind,x,y=item["kind"],item["lines"],item["exceptions"]
        _,bounds,_,_=self.planner.profiles[kind]
        dx,dy=(max(1,(hi-lo)*15//100) if hi!=lo else 0 for lo,hi in bounds)
        subset=[(err,delta) for a,b,err,delta in self.neighbors.get(kind,())
                if abs(x-a)<=dx and abs(y-b)<=dy]
        if len(subset)<2:
            return None
        peak=max(e for e,_ in subset)
        gain=fsum(v for _,v in subset)/len(subset)
        if peak>5 or gain<.5:
            return None
        model=self.planner.models
        group="extra"
        i=0
        while group in model.lad.groups:
            i+=1
            group=f"extra{i}"
        case=dict(model.scope,kind=kind,at=self.planner.now,group=group,case_id=group,
                  revision=1,lines=x,exceptions=y)
        values=model.predict(case)
        value,reason=values[self.planner.method]
        if reason:
            return None
        return dict(train=plan["support"],selection=len(subset),largest_error=peak,
                    mean_gain=gain,minutes=value,baseline=values["by_kind"][0])

    def compare(self, requests):
        ordinary=self.planner.batch(requests)
        if ordinary["status"]!="abstained" or set(ordinary["blocked"].values())!={"sparse_combination"}:
            return None
        extra=[]
        minutes=base=affected=0
        for i,item in enumerate(requests,1):
            official=self.planner.estimate(**item)
            quantity=item["quantity"]
            if official["status"]=="preview":
                estimate,reference=official["estimate"],official["baseline"]
            else:
                note=self.supplement(item,official)
                if not note:
                    return None
                extra.append(dict(row=i,quantity=quantity,**note))
                affected+=quantity
                estimate,reference=note["minutes"],note["baseline"]
            minutes+=quantity*estimate
            base+=quantity*reference
        return dict(status="example_only",rows=len(requests),quantity=ordinary["quantity"],
                    simulated_minutes=round(minutes,6),type_reference_minutes=base,
                    affected=affected,extra_if_eight_minutes_later=8*affected,
                    details=extra,advisory_only=True,deployment="hold")
