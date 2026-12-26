"""Repeat the frozen follow-up cohorts. No example files or user data are read."""
from pathlib import Path
import json
import sys

from .feedback import compare
from .replay4213 import replay
from .studio import evaluate
from .prospective import study as future
from .sentinels import TESTS, study as warning
from .workload import study as workload
from .censoring import MODES as LOSSES, study as loss, sample
from sovia_ml.practice import MODES


def checks():
    yield "feedback",compare(8100)
    yield "prior_diagnostic",replay()
    for mode in MODES:
        yield "selection_"+mode,evaluate(mode,10100,20)
    for name in TESTS:
        yield "stress_"+name,warning(name,15100,60)
    for mode in MODES:
        yield "fourth_"+mode,future(mode,12100,20)
    for mode in ("linear","nonlinear"):
        yield "totals_"+mode,workload(mode,18100,40)
    for mode in LOSSES:
        yield "loss_"+mode,loss(mode,21100,60)


def archived():
    directory=Path(__file__).resolve().parents[1]/"docs"
    expected=json.loads((directory/"ML-STUDIO-RESULTS.json").read_bytes())
    change=json.loads((directory/"ML-MISSING-RESULTS.json").read_bytes())
    if set(change)!= {"additional_reasons","new_cohorts"}:
        raise ValueError("unknown evidence fields")
    for k,counts in change["additional_reasons"].items():
        if set(counts)!={"selective_missing"} or "selective_missing" in expected[k]["reasons"]:
            raise ValueError("would overwrite a prior measurement")
        expected[k]["reasons"].update(counts)
    if set(expected)&set(change["new_cohorts"]):
        raise ValueError("would replace archived cohorts")
    return {**expected,**change["new_cohorts"]}


def check_limits(d):
    required = ["feedback"]+[k+mode for mode in MODES for k in ["selection_","fourth_"]]
    if not all(d[k]["meets_plan"] for k in required):
        raise ValueError("failed cohort")
    for name in TESTS:
        shown=d["stress_"+name]["shown"]
        if (name=="ordinary" and shown<57) or (name!="ordinary" and shown):
            raise ValueError("failed warning check")
    for mode in ("linear","nonlinear"):
        entry=d["totals_"+mode]
        if not entry["changed"]["conditional_pass"] or entry["normal"]["prefer_pred_avg"]:
            raise ValueError("revisit default calculation")
    for mode in ("clean","uniform","hidden_high","hidden_low"):
        flagged=d["loss_"+mode]["reasons"].get("selective_missing",0)
        if (mode.startswith("hidden_") and flagged<54) or (not mode.startswith("hidden_") and flagged>3):
            raise ValueError("selective loss check failed")
    if any(sample(seed,"uniform")[0]!=sample(seed,"unpredictable")[0] for seed in range(21100,21160)):
        raise ValueError("masked observations must match")
    for key in ("shown","reasons"):
        if d["loss_uniform"][key]!=d["loss_unpredictable"][key]:
            raise ValueError("unobservable delays cannot change predictions")


if __name__=="__main__":
    save=len(sys.argv)==3 and sys.argv[1]=="--new-snapshot"
    if not save and len(sys.argv)>1:
        raise SystemExit("python -m benchmarks.studio_verify [--new-snapshot NEW_PATH]")
    expected={} if save else archived()
    results={}
    for key,values in checks():
        if not save and values!=expected.get(key):
            raise SystemExit(f"Changed result in {key}. Inspect; do not replace archived evidence.")
        results[key]=values
        print(key,flush=True)
    check_limits(results)
    if save:
        with Path(sys.argv[2]).open("x",encoding="utf8",newline="\n") as stream:
            json.dump(results,stream,sort_keys=True,indent=2,allow_nan=False)
            stream.write("\n")
    elif results!=expected:
        raise SystemExit("Snapshot key set changed")
    print("Synthetic evaluation only. No release authority.")
