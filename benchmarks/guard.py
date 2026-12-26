"""Out-of-seed BOA replay after the first comparison. No online threshold."""
import json
from statistics import mean
from .operations import Advisor, START, confusion, err, paired, sample, snapshot, split


def flags(batch, t):
    return [(y, base if t is None or value is None else int(value >= t))
            for y, base, value in batch]


def loss(pairs):
    return sum(err(*p) for p in pairs)


def within(base, trial, margin):
    return all(base[k] is not None and trial[k] is not None and trial[k] <= base[k]+limit
               for k,limit in [("fnr",.05), ("fpr",margin)])


def choose(dev):
    base = flags(dev,None)
    best, cost = None, loss(base)
    for step in range(1,20):
        t = step/20
        proposed = flags(dev,t)
        if loss(proposed) < cost and within(confusion(base),confusion(proposed),0):
            best, cost = t, loss(proposed)
    return best


def trial(seed):
    scope, rows = sample("machine-age",seed)
    tune,test,end = (START+n*3600 for n in [300,400,500])
    (train,dev,final),crossed = split(rows,scope,tune,test,end)
    model = Advisor(train,scope,tune)

    def inputs(records,until):
        for r in records:
            result = model.score(snapshot(r), r["at"])
            if r["available_at"] is not None and r["available_at"] < until:
                yield r["outcome"], result["baseline"], result["candidate"]

    t = choose(list(inputs(dev,test)))
    held = list(inputs(final,end))
    base, trial = flags(held,None), flags(held,t)
    a,b = confusion(base), confusion(trial)
    return dict(seed=seed,threshold=t, evaluated=len(held), pending=len(final)-len(held),
                quarantined=crossed, rule=a, candidate=b, safe=within(a,b,.05),
                gain=(loss(base)-loss(trial))/len(held))


def report():
    runs = [trial(i) for i in range(3100,3120)]
    gains = paired([r["gain"] for r in runs])
    unsafe = sum(not r["safe"] for r in runs)
    return dict(vs=gains, violations=unsafe, retained_rule=sum(r["threshold"] is None for r in runs),
                evaluated=sum(r["evaluated"] for r in runs),
                simulation_pass=not unsafe and gains["interval"][0]>0 and mean(r["gain"] for r in runs)>=.05,
                deployment="hold", runs=runs)


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True))
