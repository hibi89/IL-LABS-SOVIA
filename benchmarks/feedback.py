"""ML15 preregistered matching of each perturbation to the same observations."""
from collections import Counter
from dataclasses import replace
import json
from random import Random
import sys

from sovia_ml.feedback import Point, monitor
from .operations import START

BOUNDARY = START+100*3600
END = START+220*3600
SCOPE = ("demo","p1","synthetic","review","fixed20")
SCENARIOS = ("stable","delay","missing","partial")


def events(seed):
    rng = Random(seed)
    points = []
    for i in range(220):
        if i%5 == 0:
            effect = rng.gauss(0,.7)
        truth = max(0,20+rng.gauss(0,2)+effect)
        at = START+i*3600
        available = at+rng.randint(1,4)*3600
        if rng.random() < .04:
            truth = available = None
        points.append(Point(SCOPE,f"g{i}",at,20,20,truth,available))
    return points


def change(points, mode):
    if mode not in SCENARIOS:
        raise ValueError(mode)
    result = []
    for i,p in enumerate(points):
        if p.at >= BOUNDARY and p.actual is not None:
            if mode == "delay" or (mode == "partial" and i%5 == 0):
                p = replace(p,actual=p.actual+8)
            elif mode == "missing" and i%5 < 2:
                p = replace(p,actual=None,available=None)
        result.append(p)
    return result


def compare(start):
    counts = {k:Counter() for k in SCENARIOS}
    for seed in range(start,start+60):
        pts = events(seed)
        for name in SCENARIOS:
            result = monitor(change(pts,name),BOUNDARY,END)
            counts[name][result["status"]] += 1
    return dict(counts=counts, first_seed=start,
                meets_plan=(counts["stable"]["no_alert"]>=57 and counts["delay"]["review"]>=57
                            and counts["missing"]["incomplete"]>=57))


if __name__ == "__main__":
    for start in ([6100,8100] if "--confirm" in sys.argv else [6100]):
        print(json.dumps(compare(start),sort_keys=True))
