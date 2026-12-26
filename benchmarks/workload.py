"""Compare totals with and without knowing the next 100 workloads."""
import json
from random import Random
from statistics import fmean
import sys

from benchmarks.operations import paired
from benchmarks.prospective import raw_records
from sovia_ml.practice import END, example
from sovia_ml.studio import session


def future(mode,seed,heavy):
    rng=Random(seed+40000)
    for _ in range(100):
        kind=rng.randrange(2)
        x=rng.randint(18,27) if heavy else rng.randint(1,30)
        y=rng.randint(3,4) if heavy else rng.randint(0,5)
        center=1+kind*3+x*.47+y*2.1
        if mode=="nonlinear":
            center=5+kind*3+9*(x>=16)+11*(y>=3)-16*(x>=16 and y>=3)
        yield ("특별" if kind else "일반"),x,y,max(1,round(center+rng.gauss(0,1.6)))


def measure(mode,seed):
    data=example(mode,seed)
    rows=raw_records(data)
    aliases={}
    for r in rows:
        aliases.setdefault(r[5],f"k{len(aliases)+1:03d}")
    historical=100*fmean(int(r[8]) for r in rows if r[8])
    report,planner=session(data,END)
    predicted=100*report["evaluation"][report["chosen"]]["mean_estimate"]
    pairs=[]
    for heavy in [False,True]:
        batch=list(future(mode,seed,heavy))
        forecasts=[planner.estimate(aliases[k],x,y) for k,x,y,_ in batch]
        actual=sum(row[3] for row in batch)
        outcome=dict(history=abs(historical-actual),pred_avg=abs(predicted-actual))
        if all(p["status"]=="preview" for p in forecasts):
            outcome.update(conditioned=abs(sum(p["estimate"] for p in forecasts)-actual),
                           by_kind=abs(sum(p["baseline"] for p in forecasts)-actual))
        pairs.append(outcome)
    return pairs


def summarize(values):
    shown=[p for p in values if "conditioned" in p]
    agg=lambda seq,key: round(fmean(p[key] for p in seq),3) if seq else None
    uncond=paired([r["history"]-r["pred_avg"] for r in values])
    gain=paired([r["by_kind"]-r["conditioned"] for r in shown])
    def met(g):
        return bool(g and g["gain"]>=5 and g["interval"][0]>0)
    return dict(n=len(values),current_prediction=agg(values,"pred_avg"),history=agg(values,"history"),
                vs_history=uncond,prefer_pred_avg=met(uncond),
                displayed=len(shown),with_features=agg(shown,"conditioned"),
                matched_history=agg(shown,"history"),matched_kind=agg(shown,"by_kind"),
                vs_kind=gain,conditional_pass=met(gain) and len(shown)>=.75*len(values))


def study(mode,start,n):
    runs=[measure(mode,s) for s in range(start,start+n)]
    return dict(mode=mode,seed=start,normal=summarize([r[0] for r in runs]),
                changed=summarize([r[1] for r in runs]))


if __name__=="__main__":
    start,n=(18100,40) if "--confirm" in sys.argv else (17100,20)
    for mode in ("linear","nonlinear"):
        print(json.dumps(study(mode,start,n)),flush=True)
