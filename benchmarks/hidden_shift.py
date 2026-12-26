"""Diagnostic control: outcome changes without any visible feature change."""
import json
from statistics import mean
from .operations import START, sample, snapshot, split
from .later import CUTOFF, END
from sovia_ml.operations import Advisor


def diagnostic():
    scope, rows = sample("nebius",4213,800)
    (train,later,_),_ = split(rows,scope,CUTOFF,END,END+1)
    model = Advisor(train,scope,CUTOFF)
    estimates = []
    abstained = 0
    for r in sorted(later,key=lambda row:row["at"]):
        s = model.score(snapshot(r),r["at"])
        abstained += int(s["reason"] is not None)
        estimates.append(s["baseline"] if s["candidate"] is None else s["candidate"])
    truth = [(r["outcome"],v) for r,v in zip(sorted(later,key=lambda row:row["at"]), estimates)
             if r["available_at"] is not None and r["available_at"] < END]

    def errors(extra):
        diffs = [actual+extra-v for actual,v in truth]
        return dict(mae=round(mean(map(abs,diffs)),4), under_by_over_5=sum(d>5 for d in diffs))
    return dict(seed=4213, source="synthetic", evaluated=len(truth), pending=len(later)-len(truth),
                fallback=abstained, original=errors(0), delayed=errors(8), deployment="hold")


if __name__ == "__main__":
    print(json.dumps(diagnostic(),sort_keys=True))
