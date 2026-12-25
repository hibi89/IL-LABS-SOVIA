"""Build compact CLI examples from fictitious cases."""
import json
from pathlib import Path
from .operations import sample, snapshot


def fixture(task):
    scope, rows = sample(task, n=100)
    case = snapshot(rows[85])
    return dict(schema="sovia.ops/1", scope=scope, training=rows[:80], case=case,
                now=case["at"]+10, enabled=True, version="ops-1")


def batch():
    request = fixture("nebius")
    case = request.pop("case")
    request.update(schema="sovia.review/1", thresholds=[1000000,750000,500000],
                   cases=[dict(case=dict(case, case_id=f"r{i}", group=f"b{i}", lines=5+i*5),
                               amount=amount) for i,amount in enumerate([1100000,750000,540000])])
    return request


if __name__ == "__main__":
    for name, request in [("review",batch()), ("nebius",fixture("nebius")),
                          ("boa",fixture("machine-age"))]:
        Path(f"examples/ops/{name}.json").write_text(json.dumps(request,indent=2)+"\n", encoding="utf8")

