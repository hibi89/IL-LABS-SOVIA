"""Re-use 4213 predictions. Keep first 100 later cases unchanged for reference."""
from dataclasses import replace
import json

from .operations import sample, snapshot, split
from .later import CUTOFF, END
from sovia_ml.operations import Advisor
from sovia_ml.feedback import monitor, Point


def replay():
    scope,rows = sample("nebius",4213,800)
    (train,later,_),_ = split(rows,scope,CUTOFF,END,END+1)
    model = Advisor(train,scope,CUTOFF)
    boundary = CUTOFF+100*3600
    pts = []
    for r in later:
        s = model.score(snapshot(r),r["at"])
        value = s["baseline"] if s["reason"] else s["candidate"]
        pts.append(Point(("demo","p1","synthetic","review","ops-1"),
                         r["group"],r["at"],value,s["baseline"],r["outcome"],
                         r["available_at"],bool(s["reason"])))
    altered = [replace(p,actual=p.actual+8) if p.at>=boundary and p.actual is not None else p
               for p in pts]
    results = {}
    for name,points in [("original",pts),("later_plus8",altered)]:
        r = monitor(points,boundary,END)
        results[name] = dict(status=r["status"],delta_mae=round(r["delta_mae"],4),
                             under=r["recent"]["under"],n=r["recent"]["complete"])
    return results


if __name__ == "__main__":
    print(json.dumps(replay(),sort_keys=True))
