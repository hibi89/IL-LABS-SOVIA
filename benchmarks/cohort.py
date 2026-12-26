"""Synthetic historical prediction receipts and separate result ledger."""
from pathlib import Path
import json
import sys

from ml_bridge.reader import IDENTITY
from ml_bridge.export import prediction
from .fixtures import fixture


def example():
    request=fixture("nebius")
    start=request["case"]["at"]
    data=dict(schema="il.feedback/1",boundary=start+100*3600,as_of=start+220*3600,
              expected=[],deliveries=[],confirmed=[])
    # This exercises the transport only. Labels deliberately inject a loss step.
    for i in range(220):
        at=start+i*3600
        case=dict(request["case"],case_id=f"r{i}",group=f"example{i}",at=at)
        event=f"e{i}"
        pred=prediction(dict(request,case=case,now=at+2),event,"batch","b14125f")
        data["expected"].append(dict(identity={k:pred[k] for k in IDENTITY},
                                     group=case["group"],kind="normal"))
        data["deliveries"].append(dict(received_at=at+3,prediction=pred))
        data["confirmed"].append(dict(event_id=event,available_at=at+300,minutes=14+8*(i>=100)))
    return data


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("python -m benchmarks.cohort <new-file.json>")
    with Path(sys.argv[1]).open("x",encoding="utf8") as out:
        json.dump(example(),out)
