"""Retrospective ops-1 loss checks. Never use an expired record for live work."""
from collections import Counter, defaultdict
from pathlib import Path
import json

from sovia_ml.core import count, keys, label
from sovia_ml.feedback import MAX_TIME, Point, monitor, safeguards
from .reader import MODEL, identity, require, unique, validate


def load_cohort(path):
    with Path(path).open("rb") as source:
        raw = source.read(4194305)
    require(len(raw) <= 4194304)
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def audit(data):
    """Read a frozen manifest and independent outcomes. No action or writes."""
    keys(data,"schema","boundary","as_of","expected","deliveries","confirmed")
    require(data["schema"]=="il.feedback/1")
    cut=count(data["boundary"],1,MAX_TIME)
    end=count(data["as_of"],cut+1,MAX_TIME)
    for key,limit in (("expected",4096),("deliveries",8192),("confirmed",4096)):
        require(type(data[key]) is list and len(data[key])<=limit)
    manifest,groups,cases = {},set(),set()
    scope=None
    for item in data["expected"]:
        keys(item,"identity","group","kind")
        e=item["identity"]
        identity(e)
        label(item["kind"])
        group=label(item["group"])
        frozen=(e["tenant_alias"],e["policy_version"],e["source_kind"],e["build_ref"],MODEL)
        if scope is None:
            scope=frozen
        require(scope==frozen and e["observed_at"]<end)
        require(e["event_id"] not in manifest and group not in groups and e["case_id"] not in cases)
        manifest[e["event_id"]]=item
        groups.add(group)
        cases.add(e["case_id"])
    require(bool(scope))
    accepted={}
    copies=0
    for item in data["deliveries"]:
        keys(item,"received_at","prediction")
        record=item["prediction"]
        require(type(record) is dict)
        event=label(record.get("event_id"))
        require(event in manifest)
        e=manifest[event]["identity"]
        validate(record,e)
        t=count(item["received_at"],e["observed_at"],MAX_TIME)
        require(t<end)
        if event in accepted:
            previous,first=accepted[event]
            require(record==previous)
            copies+=1
            t=min(t,first)
        accepted[event]=(record,t)
    truths={}
    for item in data["confirmed"]:
        keys(item,"event_id","available_at","minutes")
        event=label(item["event_id"])
        require(event in manifest and event not in truths)
        available=count(item["available_at"],manifest[event]["identity"]["observed_at"],MAX_TIME)
        truths[event]=(count(item["minutes"],0,1000000),available)
    points=[]
    missing=late=0
    per_type=defaultdict(Counter)
    for event,item in manifest.items():
        e=item["identity"]
        if event not in accepted:
            missing+=1
            continue
        record,t=accepted[event]
        minutes,arrived=truths.get(event,(None,None))
        horizon=cut if e["observed_at"]<cut else end
        if t>=min(record["expires_at"],horizon) or (arrived is not None and arrived<=t):
            late+=1
            continue
        base=record["baseline"]
        abstain=record["estimate"] is None
        p=Point(scope,item["group"],e["observed_at"],base if abstain else record["estimate"],
                base,minutes,arrived,abstain)
        points.append(p)
        if p.at>=cut:
            counts=per_type[item["kind"]]
            counts["total"]+=1
            counts["pending"]+=int(not p.known(end))
            counts["fallback"]+=int(abstain)
    out=dict(schema="il.feedback.summary/1",source_kind=scope[2],model_version=MODEL,
             expected=len(manifest),duplicates=copies,missing=missing,late=late,
             status="unknown",verification="unknown",advisory_only=True,deployment="hold")
    if missing or late:
        return out
    points.sort(key=lambda p:(p.at,p.key))
    result=monitor(points,cut,end)
    types=[dict(kind=k,**v) for k,v in per_type.items()]
    checks=safeguards([p for p in points if p.at<cut],[p for p in points if p.at>=cut],cut,end,types)
    checks["affected_count"]=len(checks.pop("affected"))
    return dict(out,status="review" if checks["reasons"] else result["status"],
                feedback=result,safeguards=checks)
