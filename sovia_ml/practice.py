"""Local practice data. No downloaded or customer records."""
import csv
from datetime import datetime
from io import StringIO
from random import Random

from .intake import KOREAN,KST
from .core import check

BEGIN = 1767225600
MODES = ("linear","nonlinear","noise","delay","missing")
END = BEGIN+(599+25)*3600


def date_time(t):
    return datetime.fromtimestamp(t,KST).strftime("%Y-%m-%d %H:%M:%S")


def example(mode="linear",seed=5500):
    check(mode in MODES,"unknown_scenario")
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(KOREAN)
    rng = Random(seed)
    for i in range(600):
        at = BEGIN+i*3600
        kind = rng.randrange(2)
        lines = rng.randint(1,30)
        exceptions = rng.randint(0,5)
        center = 1+kind*3+lines*.47+exceptions*2.1
        if mode == "nonlinear":
            a,b = lines>=16, exceptions>=3
            center = 5+kind*3+9*a+11*b-16*(a and b)
        elif mode == "noise":
            center = 15
        elif mode == "delay" and i >= 420:
            center += 8
        actual = max(1,round(center+rng.gauss(0,1.6)))
        delay = rng.randint(1,4)
        missing = rng.random()<.04 or (mode=="missing" and i>=420 and i%5<2)
        writer.writerow(["demo","p1","모의",f"r{i:04}",date_time(at),"특별" if kind else "일반",
                         lines,exceptions,"" if missing else actual,
                         "" if missing else date_time(at+delay*3600)])
    return output.getvalue().encode("utf-8-sig")
