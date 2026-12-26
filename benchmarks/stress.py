"""Deterministic generated stress inputs, strictly local and synthetic."""
import csv
from io import StringIO
from random import Random

from .parity import compare
from .censoring import sample, MODES
from .sentinels import TESTS, perturb, AS_OF
from sovia_ml.practice import BEGIN, END, example
from sovia_ml.intake import KOREAN,HEADERS


def stress_inputs():
    yield "unicode",example().decode("utf-8-sig").encode("cp949"),END,None
    yield "empty",b"",END,None
    yield "wrong_header",b"other",END,None
    yield "unterminated",b'"broken',END,None
    yield "huge",b"0"*1048577,END,None
    for key in MODES:
        yield key,sample(20100,key)[0],END,None
    for key in TESTS:
        yield key,perturb(key,16200),AS_OF,None
    for name in ("small","wide","tie","skew","blank","large","single","same_time","empty_truth",
                 "future","holes","balanced","ordered","constant","all_missing","outside","broad",
                 "sudden","weak","low","sparse","rare","uniform","extreme","new"):
        rng=Random(1191)
        output=StringIO(newline="")
        out=csv.writer(output)
        out.writerow(HEADERS)
        n=240 if name=="small" else 4096 if name=="wide" else 509
        for i in range(n):
            x,y = rng.randint(0,28),rng.randint(0,5)
            kind = rng.randint(0,1)
            if name=="single":kind=0
            if name=="rare":kind=1 if i%40==0 else 0
            if name=="balanced":kind=i%2
            if name=="uniform":y=0
            if name=="constant":x=y=5
            if name=="skew":x=rng.choice([1,1,1,1,30000])
            if name=="broad":kind=i%14
            if name=="sparse":kind=i%100
            if name=="sudden" and i>n-100:y=8
            if name=="outside" and i%9==0 and i>n*.7:x=500
            if name=="new" and i>n*.7:kind=3
            if name=="large":x=999960+x
            if name=="extreme":x=rng.randint(0,1000000)
            if name=="holes":y+=x
            if name=="ordered":x=i%40
            outcome=max(0,round((x%50)*.8+2*(y%30)+kind*3+rng.gauss(0,2)))
            if name=="weak":outcome=rng.randint(10,20)
            if name=="low":outcome=0
            if name=="tie":outcome=x//10+2*kind
            if name=="blank" and i%4==0:y=""
            if name=="all_missing":x=y=""
            at=BEGIN+(i if name!="same_time" else i//7*7)*3600
            available=at+3600
            if name=="future" and i%5==0:available=BEGIN+n*7200
            if name=="empty_truth":outcome=available=""
            out.writerow(["demo","p1","synthetic",f"r{i:04}",at,f"k{kind}",x,y,outcome,available])
        yield name,output.getvalue().encode(),BEGIN+(n+25)*3600,None
    for i,value in [(3,"r0000"),(4,"0000-02-30 88:00"),(4,"2025-02-29 13:00"),
                    (4,"2031-06-03T23:23+15:00"),(4,"2026-01-01T12:00Z"),
                    (4,"0"),(4,"-20"),(5,"x" * 64),(5,"_"),(6,"1.0"),(6,"000005"),
                    (7,"1000001"),(7,"=4-1"),(8,"NaN"),(9,"")]:
        rows=list(csv.reader(StringIO(example().decode("utf-8-sig"))))
        rows[2][i]=value
        s=StringIO()
        csv.writer(s).writerows(rows)
        yield f"edit{i}/{value}",s.getvalue().encode(),END,None


if __name__=="__main__":
    raise SystemExit(int(bool(compare(stress_inputs()))))
