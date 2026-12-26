"""Offline machine-readable entry point. No uploads, telemetry or persistence."""
import argparse
import json
from pathlib import Path
import sys
from time import time

from .core import Invalid, check
from .intake import timestamp, LIMIT, readiness, ReceiptMismatch
from .studio import session
from .practice import MODES, example, END


def main(args=None):
    parser=argparse.ArgumentParser(description="Local review time analysis")
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv",metavar="PATH")
    source.add_argument("--example",choices=MODES+("sparse",))
    parser.add_argument("--as-of",help="Exclusive end in UTC seconds or ISO timestamp, naive input means KST")
    parser.add_argument("--receipts",metavar="EXPECTED.csv",help="Match an independent eight-column intake list before estimating")
    parser.add_argument("--cuts",nargs=2,metavar=("SELECT_FROM","EVALUATE_FROM"))
    scenario=parser.add_mutually_exclusive_group()
    scenario.add_argument("--check",action="store_true")
    scenario.add_argument("--batch",metavar="SCENARIOS.json")
    scenario.add_argument("--plan",nargs=4,metavar=("KIND_ALIAS","LINES","EXCEPTIONS","QUANTITY"))
    a=parser.parse_args(args)
    try:
        trial=a.example=="sparse"
        if trial:
            from .support import practice_case, SelectionEvidence
            raw=practice_case()
        elif a.example:
            raw=example(a.example)
        elif a.csv=="-":
            raw=sys.stdin.buffer.read(LIMIT+1)
        else:
            with Path(a.csv).open("rb") as stream:
                raw=stream.read(LIMIT+1)
        end = timestamp(a.as_of) if a.as_of else END if a.example else int(time())
        receipts=None
        if a.receipts is not None:
            check(a.csv is not None and a.receipts!="-","receipt_source")
            with Path(a.receipts).open("rb") as stream:
                receipts=stream.read(LIMIT+1)
        if a.check:
            check(not a.cuts,"invalid_cuts")
            print(json.dumps(readiness(raw,end,receipts=receipts),indent=2))
            return 0
        cuts = tuple(map(timestamp,a.cuts)) if a.cuts else None
        r,planner=session(raw,end,cuts,receipts=receipts)
        items=None
        if a.batch:
            from .__main__ import unique
            with Path(a.batch).open("rb") as stream:
                content=stream.read(65537)
            check(len(content)<=65536,"invalid_batch")
            items=json.loads(content.decode("utf-8-sig"),object_pairs_hook=unique)
            r["scenario"]=planner.batch(items)
        if a.plan:
            check(any(t["kind"]==a.plan[0] for t in r["segments"]),"invalid_type")
            check(all(v.isascii() and v.isdigit() and len(v)<=7 for v in a.plan[1:]),"invalid_count")
            items=[dict(kind=a.plan[0],lines=int(a.plan[1]),exceptions=int(a.plan[2]),quantity=int(a.plan[3]))]
            r["scenario"]=planner.estimate(**items[0])
        if trial and items:
            extra=SelectionEvidence(r,planner,raw).compare(items)
            if extra is not None:
                r["research_comparison"]=extra
        print(json.dumps(r,allow_nan=False,indent=2))
        return 0
    except ReceiptMismatch as exc:
        print(json.dumps({"error":str(exc),"receipts":exc.summary,"deployment":"hold"}))
        return 2
    except (OSError,ValueError,RecursionError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,Invalid) else "unreadable_input",
                          "deployment":"hold"}))
        return 2


if __name__=="__main__":
    sys.exit(main())
