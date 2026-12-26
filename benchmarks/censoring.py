"""Probe selective loss of labels; never pass removed outcomes to the checker."""
from collections import Counter
import csv
from io import StringIO
import json
from random import Random
from statistics import fmean
import sys

from sovia_ml.practice import example, END
from sovia_ml.studio import analyze_csv

MODES=("clean","uniform","hidden_high","hidden_low","unpredictable")


def sample(seed,mode):
    if mode not in MODES:
        raise ValueError("invalid_mode")
    rows=list(csv.reader(StringIO(example("linear",seed).decode("utf-8-sig"))))
    later=rows[421:]
    truth={i:int(r[8]) for i,r in enumerate(later) if r[8]}
    remove=[]
    if mode in ("uniform","unpredictable"):
        remove=Random(seed+20571).sample(list(truth),18)
    if mode in ("hidden_high","hidden_low"):
        remove=sorted(truth,key=truth.get,reverse=mode=="hidden_high")[:18]
    for i in remove:
        if mode=="unpredictable":
            truth[i]+=12
        later[i][8:]=["",""]
    s=StringIO()
    csv.writer(s).writerows(rows)
    difference=fmean(int(r[8]) for r in later if r[8])-fmean(truth.values())
    return s.getvalue().encode(),difference


def study(mode,start,n):
    shown=0
    reasons=Counter()
    gaps=[]
    for seed in range(start,start+n):
        raw,diff=sample(seed,mode)
        r=analyze_csv(raw,END)
        shown+=int(r["display"]=="preview")
        reasons.update(r["issues"])
        gaps.append(diff)
    return dict(mode=mode,start=start,n=n,shown=shown,mean_bias=round(fmean(gaps),4),reasons=reasons)


if __name__=="__main__":
    start,n=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (19100,30)
    for mode in MODES:
        print(json.dumps(study(mode,start,n)),flush=True)
