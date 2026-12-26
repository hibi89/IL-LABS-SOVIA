"""Numerical and disposition parity across JS and Python. Uses local Node 18+."""
import base64
import json
from math import isclose
from pathlib import Path
from random import Random
from subprocess import Popen, PIPE
import sys

from sovia_ml import Invalid
from sovia_ml.intake import ReceiptMismatch
from sovia_ml.practice import example, MODES, END
from sovia_ml.studio import session


def streams():
    return {str(k):Random(k).getstate()[1][:-1] for k in (349,9281)}


def differences(a,b,key=""):
    if type(a) in (int,float) and type(b) in (int,float):
        if not isclose(a,b,rel_tol=1e-9,abs_tol=2e-6):
            yield key,a,b
    elif type(a) is dict and type(b) is dict and a.keys()==b.keys():
        for k,v in a.items():
            yield from differences(v,b[k],key+"."+k)
    elif type(a) is list and type(b) is list and len(a)==len(b):
        for i,(x,y) in enumerate(zip(a,b)):
            yield from differences(x,y,f"{key}[{i}]")
    elif a!=b or type(a) is not type(b):
        yield key,str(a)[:80],str(b)[:80]


def compare(inputs):
    failures=0
    n=0
    seeds=streams()
    script=Path(__file__).resolve().parents[1]/"web"/"parity.js"
    with Popen(["node",str(script)],stdin=PIPE,stdout=PIPE,text=True,encoding="utf8") as node:
        plans=[[k,x,y,17] for k in ["k001","k002","k003"] for x,y in [(0,0),(2,5),(15,2),(25,3),(900,0)]]
        for label,data,now,cuts,*pair in inputs:
            ledger=pair[0] if pair else None
            second=base64.b64encode(ledger).decode("ascii") if ledger is not None else None
            encoded=base64.b64encode(data).decode("ascii")
            node.stdin.write(json.dumps([seeds,encoded,now,cuts,plans,second])+"\n")
            node.stdin.flush()
            seeds=None
            browser=json.loads(node.stdout.readline())
            try:
                py,planner=session(data,now,cuts,receipts=ledger)
                py["probes"]=[planner.estimate(*v) for v in plans]
                rows=[dict(zip(("kind","lines","exceptions","quantity"),v)) for v in plans]
                py["batches"]=[planner.batch([rows[2],rows[7]]),planner.batch(rows)]
            except ReceiptMismatch as ex:
                py={"error":str(ex),"receipts":ex.summary}
            except Invalid as ex:
                py={"error":str(ex)}
            diff=list(differences(py,browser))
            n+=1
            if diff:
                failures+=1
                if failures<=5:
                    print(label,len(diff),diff[:2])
        node.stdin.close()
        if node.wait()!=0:
            raise RuntimeError("node_exit")
    print("Compared",n,"mismatches",failures,flush=True)
    return failures


if __name__=="__main__":
    seeds=range(10100,10120) if "--all" in sys.argv else (5500,10100)
    sys.exit(int(bool(compare((f"{mode}/{s}",example(mode,s),END,None)
                              for s in seeds for mode in MODES))))
