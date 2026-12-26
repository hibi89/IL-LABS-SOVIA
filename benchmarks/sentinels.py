"""Prospective stress cases, scored as of five hours after the last receipt."""
from collections import Counter
import csv
from io import StringIO
import json
import sys

from sovia_ml.practice import example, END
from sovia_ml.studio import analyze_csv

AS_OF = END-20*3600
TESTS = ("ordinary","latest_delay","kind_missing","latest_missing","kind_outside")


def perturb(name,seed):
    assert name in TESTS
    rows = list(csv.reader(StringIO(example("linear",seed).decode("utf-8-sig"))))
    special = 0
    for i,r in enumerate(rows[1:]):
        if i < 420:
            continue
        if r[5]=="특별":
            special += 1
            if name=="kind_missing" and special%3==0:
                r[-2:] = ["",""]
            if name=="kind_outside":
                r[6] = "80"
        if i>=588:
            if name=="latest_missing":
                r[-2:] = ["",""]
            if name=="latest_delay" and r[-2]:
                r[-2] = str(int(r[-2])+12)
    s = StringIO()
    csv.writer(s).writerows(rows)
    return s.getvalue().encode("utf-8")


def study(name,start,n):
    values = [analyze_csv(perturb(name,seed),AS_OF) for seed in range(start,start+n)]
    return dict(scenario=name,start=start,n=n,shown=sum(r["display"]=="preview" for r in values),
                reasons=Counter(k for r in values for k in r["issues"]))


if __name__=="__main__":
    start=int(sys.argv[1]) if len(sys.argv)>1 else 13100
    n=int(sys.argv[2]) if len(sys.argv)>2 else 30
    for name in TESTS:
        print(json.dumps(study(name,start,n)),flush=True)
