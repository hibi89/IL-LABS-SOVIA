"""Recheck the entire support grid against the product and an independent implementation."""
import base64
import json
from pathlib import Path
from subprocess import Popen,PIPE
import sys

from .local_support import evidence,supplemental
from .parity import streams,differences
from sovia_ml.studio import session
from sovia_ml.practice import END,example
from sovia_ml.support import SelectionEvidence


def grid(data):
    report,planner=session(data,END)
    reference=evidence(data,report,planner)
    trial=SelectionEvidence(report,planner,data)
    seen={"strict":0,"held":0,"added":[]}
    for kind in ("k001","k002"):
        for x in range(1,31):
            for y in range(6):
                case=dict(kind=kind,lines=x,exceptions=y,quantity=1)
                q=planner.estimate(**case)
                if q["status"]=="preview":
                    seen["strict"]+=1
                    continue
                seen["held"]+=1
                new=trial.compare([case])
                expected=supplemental(planner,reference,(kind,x,y),q)
                if bool(new)!=bool(expected):
                    raise ValueError("trial eligibility changed")
                if new:
                    if new["simulated_minutes"]!=expected[0] or new["type_reference_minutes"]!=expected[1]:
                        raise ValueError("trial replay changed")
                    seen["added"].append([kind,x,y,new])
    return seen


def verify(full):
    root=Path(__file__).resolve().parents[1]
    expected=json.loads((root/"docs/ML-SUPPORT-RESULTS.json").read_bytes())
    streams_once=streams()
    n=160 if full else 3
    with Popen(["node",str(root/"web"/"parity.js")],stdin=PIPE,stdout=PIPE,text=True,encoding="utf8") as proc:
        for mode in ("linear","nonlinear"):
            shown=missing=0
            for offset in range(n):
                raw=example(mode,25100+offset)
                data=[streams_once,base64.b64encode(raw).decode(),END,None,None,None,True]
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                streams_once=None
                local=grid(raw)
                browser=json.loads(proc.stdout.readline())
                error=next(differences(local,browser),None)
                if error:
                    raise ValueError((mode,25100+offset,error))
                missing+=local["held"]
                shown+=len(local["added"])
                if (offset+1)%40==0:
                    print(mode,offset+1,"cohorts matched",flush=True)
            frozen=expected[mode]["grid"]
            if full and (frozen["unsupported"]!=missing or frozen["added"]!=shown):
                raise ValueError("support counts changed")
            print(mode,n*360,"inputs",shown,"experimental comparisons",missing,"strict abstentions",flush=True)
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("node_exit")


if __name__=="__main__":
    verify("--all" in sys.argv)
