"""Fourth-period rehearsal for genuinely new feature combinations."""
from collections import Counter
import csv
from io import StringIO
import json
from statistics import fmean
import sys

from sovia_ml.practice import example, MODES, END
from sovia_ml.studio import session


def raw_records(raw):
    return list(csv.reader(StringIO(raw.decode("utf-8-sig"))))[1:]


def run(mode, seed):
    data = example(mode,seed)
    aliases = {}
    for r in raw_records(data):
        aliases.setdefault(r[5],f"k{len(aliases)+1:03d}")
    report,planner = session(data,END)
    # Later independent feature batch; all scoring precedes the truth join.
    rows = raw_records(example(mode,seed+20000))[-160:]
    scored = [planner.estimate(aliases[r[5]],int(r[6]),int(r[7])) for r in rows]
    held = Counter()
    error,base,hit = [],[],[]
    unknown = 0
    for row,p in zip(rows,scored,strict=True):
        if p["status"]!="preview":
            held[p["reason"]] += 1
        elif not row[8]:
            unknown += 1
        else:
            actual = int(row[8])
            error.append(abs(actual-p["estimate"]))
            base.append(abs(actual-p["baseline"]))
            hit.append(int(p["single_span"][0]<=actual<=p["single_span"][1]))
    return held,unknown,error,base,hit


def study(mode,start,n):
    held=Counter()
    unknown=0
    losses,base,hit=[],[],[]
    for seed in range(start,start+n):
        h,u,e,b,ok = run(mode,seed)
        held.update(h)
        unknown += u
        losses.extend(e)
        base.extend(b)
        hit.extend(ok)
    total = n*160
    shown = total-sum(held.values())
    met = shown == 0
    if mode in ("linear","nonlinear"):
        met = bool(shown>=.75*total and losses and fmean(base)-fmean(losses)>=.5 and fmean(hit)>=.8)
    return dict(mode=mode,start=start,n=n,total=total,preview=shown,abstentions=held,
                evaluated=len(losses),unresolved_preview=unknown,meets_plan=met,
                mae=round(fmean(losses),4) if losses else None,
                base=round(fmean(base),4) if base else None,
                coverage=round(fmean(hit),4) if hit else None)


if __name__=="__main__":
    start,n=(12100,20) if "--confirm" in sys.argv else (11100,10)
    for mode in MODES:
        print(json.dumps(study(mode,start,n)),flush=True)
