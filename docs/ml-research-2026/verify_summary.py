"""Verify aggregate consistency without re-training or opening raw data."""
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    if not __debug__:
        raise SystemExit("Run without -O")
    for path in ROOT.rglob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if not target.startswith(("https://", "http://", "#")):
                assert (path.parent / target.split("#")[0]).exists(), (path, target)
    with (ROOT / "rotation/contrasts.csv").open(encoding="utf-8") as f:
        gains = [float(r["gain"]) for r in csv.DictReader(f) if
                 (r["candidate"], r["reference"], r["budget"]) == ("rotation", "unrotated", "18")]
    assert len(gains) == 14 and sum(v > 0 for v in gains) == 5
    assert len(read("demand/sources.json")) == 56
    for study, size, n, method in [("hourly", 7, 30273, "ours"), ("transfer", 4, 32352, "transfer")]:
        data = read("demand/" + study + ".json")
        assert len(data) == size and sum(d["n"] for d in data.values()) == n
        for k, d in data.items():
            passes = d["n"] >= 2016
            for group, cutoff in [("rule", 10), ("ordinary", 5), ("challenger", 5)]:
                g = d[group]
                ref = d["mae"][g["best"]]
                gain = 100 * (1 - d["mae"][method] / ref)
                assert math.isclose(gain, g["gain"], abs_tol=1e-8), k
                passes = passes and gain >= cutoff and g["ci"][0] > 0
            assert passes == d["passed"] and not passes, k
    for year, file, counts in [("2015", "evidence", (44, 55, 54)), ("2016", "forward", (51, 78, 74))]:
        values = read("demand/disks.json")[year]["0.01"]
        summary = read("diagnosis/" + file + ".json")["summary"]
        ref = values["effect"]["reference"]
        assert (summary["ET"]["hits"], summary["change_rank"]["hits"],
                values["values"][ref]["hits"]) == counts
        assert len({v["alerts"] for v in values["values"].values()}) == 1
    for file, delta in [("aps-03", -1), ("aps-03-replay", 1)]:
        aps = read("diagnosis/" + file + ".json")["480"]
        assert aps["fusion"] - aps["ET"] == delta
    print("PASS local links, rotation, hourly, transfer, diagnostics, APS aggregates")


if __name__ == "__main__":
    main()
