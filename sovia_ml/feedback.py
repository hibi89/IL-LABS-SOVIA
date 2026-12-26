"""Point-in-time loss monitoring for delayed, possibly missing outcomes.

Each point is one independent business group. All timestamps are UTC seconds.
Only the scores, never identifiers or raw labels, appear in monitor summaries.
"""
from dataclasses import dataclass
from math import isfinite, ceil
from random import Random
from statistics import fmean

from .core import check, count, label

DAY = 86400
WINDOW = 60
MIN_WINDOW = 40
MIN_COMPLETE = 32
MAX_TIME = 4102444800


@dataclass(frozen=True)
class Point:
    scope: tuple  # tenant, policy, source, product, model
    key: str
    at: int
    estimate: float
    baseline: float
    actual: float | None
    available: int | None
    fallback: bool = False

    def __post_init__(self):
        check(type(self.scope) is tuple and len(self.scope) == 5, "invalid_feedback_scope")
        for v in self.scope:
            label(v)
        check(self.scope[2] in ("synthetic","observed"), "invalid_source")
        label(self.key)
        count(self.at, 1, MAX_TIME)
        check(type(self.fallback) is bool, "invalid_fallback")
        check(not self.fallback or self.estimate == self.baseline, "inconsistent_fallback")
        check((self.actual is None) == (self.available is None), "unpaired_truth")
        if self.available is not None:
            count(self.available, self.at, MAX_TIME)
        for value in (self.estimate, self.baseline, 0 if self.actual is None else self.actual):
            check(type(value) in (int, float) and 0 <= value <= 1000000 and isfinite(value),
                  "invalid_minutes")

    def known(self, cutoff):
        return self.available is not None and self.available < cutoff


def interval(values, other=None):
    """Percentile interval for mean(values) or mean(values) minus mean(other).

    One circular moving block per draw; the last draw is shortened to n.
    A paired comparison passes one ordered vector of within-event differences.
    """
    check(bool(values) and (other is None or bool(other)), "empty_interval")
    rng = Random(9281)

    def sampler(seq):
        n = len(seq)
        width = min(n, 5)
        whole, tail = divmod(n, width)
        extended = list(seq)*2
        blocks = [sum(extended[i:i+width]) for i in range(n)]
        ends = [sum(extended[i:i+tail]) for i in range(n)] if tail else None

        def draw():
            total = sum(rng.choices(blocks, k=whole))
            if ends:
                total += rng.choice(ends)
            return total/n
        return draw

    a = sampler(values)
    b = sampler(other) if other is not None else lambda: 0
    samples = sorted(a()-b() for _ in range(1000))
    return [samples[24], samples[974]]


def window(points, cutoff):
    mature = [p for p in points if p.at <= cutoff-DAY]
    recent = mature[-WINDOW:]
    completed = [p for p in recent if p.known(cutoff)]
    residuals = [p.actual-p.estimate for p in completed]
    absolute = list(map(abs,residuals))
    under = [int(v > 5) for v in residuals]
    stats = dict(cases=len(recent), complete=len(completed), pending=len(recent)-len(completed),
                 immature=len(points)-len(mature), fallback=sum(p.fallback for p in recent),
                 from_at=recent[0].at if recent else None, to_at=recent[-1].at if recent else None,
                 mae=fmean(absolute) if absolute else None, under=sum(under),
                 under_rate=fmean(under) if under else None,
                 bias=fmean(residuals) if residuals else None)
    return stats, absolute, under


def monitor(points, boundary, as_of):
    """Compare mature groups at two historical cuts. Ignore future completions."""
    count(boundary, 1, MAX_TIME)
    count(as_of, boundary+1, MAX_TIME)
    check(type(points) in (list,tuple) and len(points)<=10000, "feedback_size")
    check(all(type(p) is Point for p in points), "invalid_point")
    check(len({p.scope for p in points}) <= 1, "scope_mismatch")
    check(len({p.key for p in points}) == len(points), "repeated_group")
    ordered = sorted(points, key=lambda p:(p.at,p.key))
    ref, a, u = window([p for p in ordered if p.at < boundary], boundary)
    now, b, v = window([p for p in ordered if boundary <= p.at < as_of], as_of)
    result = dict(reference=ref, recent=now, status="insufficient", reasons=[],
                  delta_mae=None, delta_under_rate=None, mae_interval=None,
                  under_interval=None, advisory_only=True, deployment="hold")
    if any(w["cases"] < MIN_WINDOW for w in (ref,now)):
        result["reasons"].append("too_few_mature")
        return result
    if any(5*w["pending"] > w["cases"] for w in (ref,now)):
        result.update(status="incomplete", reasons=["late_or_missing_truth"])
        return result
    if min(len(a),len(b)) < MIN_COMPLETE:
        result["reasons"].append("too_few_confirmed")
        return result
    delta = fmean(b)-fmean(a)
    rate = fmean(v)-fmean(u)
    ci, ri = interval(b,a), interval(v,u)
    if delta >= 1.5 and ci[0] > 0:
        result["reasons"].append("higher_error")
    if rate+1e-12 >= .15 and ri[0] > 0:
        result["reasons"].append("more_underestimates")
    if any(5*w["fallback"] > w["cases"] for w in (ref,now)):
        result["reasons"].append("fallback_excess")
    result.update(status="review" if result["reasons"] else "no_alert", delta_mae=delta,
                  delta_under_rate=rate, mae_interval=ci, under_interval=ri)
    return result


def tail(points):
    """Do not divide equal timestamps at the short-window boundary."""
    return [p for p in points if p.at >= points[-12].at] if len(points)>=12 else points


def percentile(values, proportion):
    return sorted(values)[ceil(proportion*len(values))-1]


def selective_missing(points, as_of):
    """Detect concentration of missing results by pre-observed prediction rank."""
    mature = [p for p in points if p.at<=as_of-DAY and not p.fallback]
    summary = dict(eligible=len(mature),groups=[],flag=False)
    if len(mature)<80:
        return summary
    ranked = sorted(mature,key=lambda p:p.estimate)
    width = ceil(len(ranked)/4)
    for end in ("low","high"):
        if end=="low":
            group = [p for p in ranked if p.estimate<=ranked[width-1].estimate]
        else:
            group = [p for p in ranked if p.estimate>=ranked[-width].estimate]
        n = len(group)
        others = len(mature)-n
        if others<40:
            continue
        a = sum(not p.known(as_of) for p in group)
        b = sum(not p.known(as_of) for p in mature)-a
        flag = a>=8 and 10*a>=3*n and 5*(a*others-b*n)>=n*others
        summary["groups"].append(dict(tail=end,n=n,pending=a,others=others,
                                      other_pending=b,flag=flag))
        summary["flag"] |= flag
    return summary


def safeguards(reference, points, test, as_of, types):
    """Recent arrival risk and error spikes only with labels known at each cutoff."""
    reasons = []
    previous = [p for p in reference if p.known(test)]
    grace = max(3600,percentile([p.available-p.at for p in previous],.95)) if previous else None
    limit = max(5,percentile([abs(p.actual-p.estimate) for p in previous],.9)) if previous else None
    due = tail([p for p in points if p.at <= as_of-grace]) if grace else []
    overdue = sum(not p.known(as_of) for p in due)
    if len(due)>=12 and overdue*5>len(due)*2:
        reasons.append("recent_unresolved")
    latest = tail(points)
    known = [p for p in latest if p.known(as_of)]
    large = sum(abs(p.actual-p.estimate)>limit for p in known) if limit is not None else None
    if large is not None and len(known)>=8 and 4*large>=3*len(known):
        reasons.append("recent_spike")
    affected = [t["kind"] for t in types if t["total"]>=30 and
                (4*t["pending"]>t["total"] or 5*t["fallback"]>t["total"])]
    if affected:
        reasons.append("type_incomplete")
    selection = selective_missing(points,as_of)
    if selection["flag"]:
        reasons.append("selective_missing")
    return dict(selection=selection,grace_seconds=grace, expected=len(due), overdue=overdue,
                recent=len(latest), confirmed=len(known), large=large,
                error_threshold=limit, affected=affected, reasons=reasons)
