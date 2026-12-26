"""Evaluate an optional local evidence rule, leaving release methods unchanged."""
from collections import defaultdict
import json
from pathlib import Path
from random import Random
from statistics import fmean
import sys

from benchmarks.operations import paired
from benchmarks.workload import future
from benchmarks.prospective import raw_records
from sovia_ml.intake import csv_rows
from sovia_ml.studio import partition, session
from sovia_ml.practice import example, END


def evidence(raw,report,planner):
    _,_,dev,_=partition(csv_rows(raw)[0],END,report["cuts"])
    when=report["cuts"][1]
    evidence=defaultdict(list)
    for row,p in zip(dev,planner.models.batch(dev)[planner.method][0],strict=True):
        if not p.known(when) or p.fallback:
            continue
        x,y=row["lines"],row["exceptions"]
        if x is not None and y is not None:
            evidence[row["kind"]].append((x,y,abs(p.actual-p.estimate),abs(p.actual-p.baseline)))
    return evidence


def supplemental(planner,witnesses,key,plan):
    if plan["reason"]!="sparse_combination" or not 3<=plan["support"]<=4:
        return None
    kind,x,y=key
    _,bounds,width,_=planner.profiles[kind]
    wx,wy=[max(1,(hi-lo)*15//100) if hi!=lo else 0 for lo,hi in bounds]
    records=[(err,ref) for a,b,err,ref in witnesses[kind] if abs(a-x)<=wx and abs(b-y)<=wy]
    if len(records)<2 or max(e for e,_ in records)>5 or fmean(r-e for e,r in records)<.5:
        return None
    group="study"
    while group in planner.models.lad.groups:group+="_"
    case=dict(planner.models.scope,kind=kind,at=planner.now,group=group,case_id=group,
              revision=1,lines=x,exceptions=y)
    values=planner.models.predict(case)
    estimate,reason=values[planner.method]
    if reason:
        return None
    return estimate,values["by_kind"][0],width


def targets(mode,seed):
    """Create later truth after the complete 360-cell scoring pass."""
    rng=Random(90000+seed)
    for kind in (0,1):
        for x in range(1,31):
            for y in range(6):
                center=1+kind*3+x*.47+y*2.1
                if mode=="nonlinear":
                    center=5+kind*3+9*(x>=16)+11*(y>=3)-16*(x>=16 and y>=3)
                yield ("특별" if kind else "일반"),x,y,max(1,round(center+rng.gauss(0,1.6)))


def run(mode,seed):
    raw=example(mode,seed)
    report,planner=session(raw,END)
    witnesses=evidence(raw,report,planner)
    aliases={}
    for row in raw_records(raw):
        aliases.setdefault(row[5],f"k{len(aliases)+1:03d}")
    old,new={},{}
    unsupported=0
    for name,k in aliases.items():
        for x in range(1,31):
            for y in range(6):
                ident=name,x,y
                key=k,x,y
                plan=planner.estimate(*key)
                if plan["status"]=="preview":
                    old[ident]=new[ident]=(plan["estimate"],plan["baseline"],None)
                else:
                    unsupported+=1
                    proposed=supplemental(planner,witnesses,key,plan)
                    if proposed:new[ident]=proposed
        for key in [(k,0,1),(k,31,5),(k,3,6),("k999",1,1)]:
            plan=planner.estimate(*key)
            if plan["status"]=="preview" or supplemental(planner,witnesses,key,plan):
                raise ValueError("outside range")
    added=[]
    for name,x,y,truth in targets(mode,seed):
        key=name,x,y
        if key in new and key not in old:
            est,baseline,width=new[key]
            loss=abs(truth-est)
            added.append(dict(loss=loss,base=abs(truth-baseline),hit=loss<=width,under=truth-est>5,
                              shifted_loss=abs(truth+8-est),shifted_under=truth+8-est>5))
    def batch(heavy):
        work=list(future(mode,seed,heavy))
        keys=[(name,x,y) for name,x,y,_ in work]
        was=all(k in old for k in keys)
        result=dict(was=was,now=all(k in new for k in keys))
        if result["now"]:
            actual=sum(a[3] for a in work)
            predicted=sum(new[k][0] for k in keys)
            if was and sum(old[k][0] for k in keys)!=predicted:
                raise ValueError("prior estimate changed")
            result.update(base=abs(actual-sum(new[k][1] for k in keys)),loss=abs(actual-predicted))
        return result
    return dict(added=added,unsupported=unsupported,normal=batch(False),changed=batch(True))


def batch_stats(batches):
    kept=[r for r in batches if r["now"]]
    fresh=[r for r in kept if not r["was"]]
    result=dict(before=sum(r["was"] for r in batches),after=len(kept),
                vs_kind=paired([r["base"]-r["loss"] for r in kept]),
                added_vs_kind=paired([r["base"]-r["loss"] for r in fresh]))
    for name,rows in [("all",kept),("new",fresh)]:
        result[name]={k:round(fmean(r[k] for r in rows),4) if rows else None for k in ("base","loss")}
    return result


def summarize(mode,start,records):
    n=len(records)
    ordinary=batch_stats([r["normal"] for r in records])
    changed=batch_stats([r["changed"] for r in records])
    groups=[r["added"] for r in records if r["added"]]
    newly=[d for group in groups for d in group]
    grid=dict(unsupported=sum(r["unsupported"] for r in records),added=len(newly),seeds=len(groups),
              gains=paired([fmean(d["base"]-d["loss"] for d in group) for group in groups]))
    for k in ("base","loss","hit","under","shifted_loss","shifted_under"):
        grid[k]=round(fmean(d[k] for d in newly),6) if newly else None
    gates=dict(volume=ordinary["after"]>=.8*n and ordinary["after"]-ordinary["before"]>=.08*n,
               sum_error=bool(ordinary["vs_kind"] and ordinary["vs_kind"]["gain"]>=5 and
                              ordinary["vs_kind"]["interval"][0]>0),
               more_evidence=len(newly)>=100 and len(groups)>=40,
               new_error=bool(grid["gains"] and grid["gains"]["gain"]>=.5 and grid["gains"]["interval"][0]>0),
               under=bool(newly and grid["under"]<=.05),coverage=bool(newly and grid["hit"]>=.80))
    return dict(mode=mode,start=start,n=n,ordinary=ordinary,changed=changed,grid=grid,gates=gates)


def study(mode,start,n):
    results=[]
    for seed in range(start,start+n):
        results.append(run(mode,seed))
        if len(results)%40==0:print(mode,len(results),flush=True)
    return summarize(mode,start,results)


def held(start,n):
    """Check the analysis gate before evaluating any sparse branch."""
    table={}
    for mode in ("noise","delay","missing"):
        shown=0
        for seed in range(start,start+n):
            raw=example(mode,seed)
            report,planner=session(raw,END)
            w=evidence(raw,report,planner)
            for key in [("k001",1,0),("k002",30,5),("k999",23,2)]:
                p=planner.estimate(*key)
                shown+=int(p["status"]=="preview" or bool(supplemental(planner,w,key,p)))
        table[mode]=shown
        print(mode,shown,flush=True)
    return table


if __name__=="__main__":
    dev=sys.argv[1:]==["--development"]
    capture=sys.argv[1:2]==["--capture"] and len(sys.argv)==3
    if len(sys.argv)!=1 and not dev and not capture:raise SystemExit("unexpected arguments")
    start,n=(24100,40) if dev else (25100,160)
    result={}
    for mode in ("linear","nonlinear"):
        result[mode]=study(mode,start,n)
        print(json.dumps(result[mode]),flush=True)
    result["held"]=held(start,n)
    if dev:raise SystemExit(0)
    if capture:
        with Path(sys.argv[2]).open("x",encoding="utf8",newline="\n") as output:
            json.dump(result,output,indent=2,sort_keys=True)
            output.write("\n")
    else:
        path=Path(__file__).resolve().parents[1]/"docs/ML-SUPPORT-RESULTS.json"
        if result!=json.loads(path.read_bytes()):raise SystemExit("supplemental evidence changed")
        print("Independent synthetic replay matched. No deployment or approval.")
