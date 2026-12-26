"""Drop whole events, not just their results, with detached simulated intake records."""
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
from random import Random
from statistics import fmean
import sys

from sovia_ml.practice import example,END
from sovia_ml.studio import analyze_csv


def encode(rows, width=10):
    s=StringIO(newline="")
    csv.writer(s).writerows(row[:width] for row in rows)
    return s.getvalue().encode("utf-8-sig")


def sample(seed,mode):
    rows=list(csv.reader(StringIO(example("linear",seed).decode("utf-8-sig"))))
    outcomes={i:int(r[8]) for i,r in enumerate(rows) if i>=421 and r[8]}
    receipts=encode(rows,8)
    if mode=="clean":
        drop=set()
    elif mode in ("high","both"):
        drop=set(sorted(outcomes,key=outcomes.get,reverse=True)[:18])
    elif mode=="random":
        drop=set(Random(seed+13461).sample(list(outcomes),18))
    else:
        raise ValueError("unsupported mode")
    remaining=[r for i,r in enumerate(rows) if i not in drop]
    if mode=="both":
        receipts=encode(remaining,8)
    delta=fmean(x for k,x in outcomes.items() if k not in drop)-fmean(outcomes.values())
    return encode(remaining),receipts,delta


def compare(start,n,paired):
    if paired:
        from sovia_ml.intake import reconcile, ReceiptMismatch
    results={}
    for mode in ("clean","random","high","both"):
        gaps=[]
        shown=0
        after=0
        tally=Counter()
        for seed in range(start,start+n):
            raw,ledger,gap=sample(seed,mode)
            result=analyze_csv(raw,END)
            before=result["display"]=="preview"
            shown+=before
            gaps.append(gap)
            if paired:
                match=reconcile(raw,ledger,END)
                tally[match["status"]]+=1
                if mode in ("high","random"):
                    assert match["missing"]==18 and match["status"]=="mismatch"
                    try:
                        analyze_csv(raw,END,receipts=ledger)
                    except ReceiptMismatch as exc:
                        assert exc.summary==match
                    else:
                        raise ValueError("fitted to inconsistent data")
                else:
                    assert match["status"]=="matched"
                    report=analyze_csv(raw,END,receipts=ledger)
                    assert report.pop("receipts")==match
                    assert report==result
                    after+=report["display"]=="preview"
        record=dict(start=start,n=n,previous_shown=shown,mean_difference=round(fmean(gaps),4))
        if paired:
            record.update(compared_shown=after,counts=dict(tally))
        print(mode,record,flush=True)
        results[mode]=record
    return results


if __name__=="__main__":
    if sys.argv[1:]==["--baseline"]:
        compare(22100,20,False)
    elif sys.argv[1:]==["--development"]:
        compare(22100,20,True)
    elif len(sys.argv)==1:
        actual=compare(23100,60,True)
        path=Path(__file__).resolve().parents[1]/"docs/ML-RECEIPT-RESULTS.json"
        if json.loads(path.read_bytes())!=actual:
            raise SystemExit("Receipt evidence changed")
    elif sys.argv[1:2]==["--capture"] and len(sys.argv)==3:
        data=compare(23100,60,True)
        with Path(sys.argv[2]).open("x",encoding="utf8",newline="\n") as out:
            json.dump(data,out,indent=2,sort_keys=True)
            out.write("\n")
    else:
        raise SystemExit("usage: python -m benchmarks.receipts [--baseline|--development|--capture NEW_PATH]")
