"""Time-scoped advisory training and inference. No action or storage API."""
from collections import Counter, defaultdict
from statistics import median
from math import isfinite

from .core import check, count, keys, label
from .models import Estimator

VERSION = "ops-1"
FIELDS = {
    "nebius": ("lines", "exceptions"),
    "machine-age": ("queue", "remaining_minutes"),
    "traceback": ("attempts", "tool_errors"),
    "twin": ("changed_paths", "boundary_hits"),
}
ONLINE = ("nebius", "machine-age")
SCOPE = ("org", "policy", "source", "task")
META = ("case_id", "group", "at", "revision", "kind")
MAX_TIME = 4102444800


def scope_of(row):
    return tuple(row.get(k) for k in SCOPE) if isinstance(row, dict) else ()


def validate_scope(scope):
    keys(scope, *SCOPE)
    for v in scope.values():
        label(v)
    check(scope["task"] in FIELDS, "unsupported_task")
    check(scope["source"] in ("synthetic", "observed"), "unsupported_source")


def validate_case(row, task, historical=False):
    extra = ("outcome", "available_at") if historical else ()
    keys(row, *SCOPE, *META, *FIELDS[task], *extra)
    for key in ("case_id", "kind", "group"):
        label(row[key])
    count(row["at"], 1, MAX_TIME)
    count(row["revision"], 1)
    for key in FIELDS[task]:
        if row[key] is not None:
            count(row[key], 0, 1000000)
    if historical:
        if row["available_at"] is None:
            check(row["outcome"] is None, "missing_completion_time")
        else:
            count(row["available_at"], row["at"], MAX_TIME)
            count(row["outcome"], 0, 1000000 if task == "nebius" else 1)


def available(rows, scope, cutoff):
    """An event family contributes its first snapshot only, even when pending."""
    validate_scope(scope)
    count(cutoff, 1, MAX_TIME)
    check(type(rows) is list and len(rows) <= 4096, "invalid_training_size")
    selected = []
    for r in rows:
        check(type(r) is dict and all(k in r for k in SCOPE), "missing_scope")
        if scope_of(r) != scope_of(scope):
            continue
        validate_case(r, scope["task"], True)
        if r["at"] < cutoff:
            selected.append(r)
    groups = set()
    completed = []
    for r in sorted(selected, key=lambda x: (x["at"], x["case_id"], x["revision"])):
        if r["group"] in groups:
            continue
        groups.add(r["group"])
        if r["available_at"] is not None and r["available_at"] < cutoff:
            completed.append(r)
    return completed, groups


class Advisor:
    def __init__(self, rows, scope, cutoff, *, fit=True, exclude=()):
        completed, self.groups = available(rows, scope, cutoff)
        completed = [r for r in completed if r["group"] not in exclude]
        self.scope = dict(scope)
        self.cutoff = cutoff
        self.task = scope["task"]
        self.duration = self.task == "nebius"
        self.fields = FIELDS[self.task]
        self.model = None
        self.reason = "insufficient_history"
        self.medians = {}
        grouped = defaultdict(list)
        for r in completed:
            grouped[r["kind"]].append(r["outcome"])
        if self.duration:
            self.medians = {k: median(v) for k,v in grouped.items() if len(v) >= 5}
        rows = [r for r in completed if all(r[k] is not None for k in self.fields)]
        counts = Counter(r["kind"] for r in rows)
        self.kinds = sorted(k for k,n in counts.items() if n >= 5)
        rows = [r for r in rows if r["kind"] in self.kinds]
        self.n = len(rows)
        if not fit or len(rows) < 40 or len(self.kinds) > 12:
            return
        y = [r["outcome"] for r in rows]
        if not self.duration and min(sum(y), len(y)-sum(y)) < 5:
            self.reason = "insufficient_classes"
            return
        self.bounds = {k: (min(r[k] for r in rows), max(r[k] for r in rows))
                       for k in self.fields}
        self.reason = None
        try:
            self.model = Estimator([self.vector(r) for r in rows], y, self.duration)
        except (ValueError, ArithmeticError, RuntimeError):
            self.reason = "fit_failed"

    def vector(self, r):
        return [r[k] for k in self.fields] + [int(r["kind"] == k) for k in self.kinds[1:]]

    def score(self, case, now, enabled=True, version=VERSION):
        check(scope_of(case) == scope_of(self.scope), "scope_mismatch")
        validate_case(case, self.task)
        count(now, 1, MAX_TIME)
        check(self.cutoff <= case["at"] <= now, "invalid_snapshot_time")
        label(version)
        check(type(enabled) is bool, "invalid_enabled")
        base = None
        if self.duration:
            base = self.medians.get(case["kind"], 5)
        elif self.task == "machine-age" and all(case[k] is not None for k in self.fields):
            base = int(case["remaining_minutes"] <= 5*case["queue"])
        reason = self.reason
        if now >= case["at"] + 900:
            reason = "expired"
            base = None
        elif not enabled:
            reason = "disabled"
        elif version != VERSION:
            reason = "version_mismatch"
        elif case["group"] in self.groups:
            reason = "seen_group"
        elif any(case[k] is None for k in self.fields):
            reason = "missing_feature"
        elif not reason and case["kind"] not in self.kinds:
            reason = "new_kind"
        elif not reason and any(not lo <= case[k] <= hi for k,(lo,hi) in self.bounds.items()):
            reason = "outside_training_range"
        prediction = None
        if not reason:
            try:
                raw = self.model.score(self.vector(case))
                if not isfinite(raw) or raw < 0 or raw > (1000000 if self.duration else 1):
                    raise ValueError("bad prediction")
                prediction = round(raw, 6)
            except (ArithmeticError, ValueError, RuntimeError, TypeError, AttributeError):
                reason = "model_failure"
        return dict(schema="sovia.ops/1", task=self.task, org=case["org"], source=case["source"],
                    case_id=case["case_id"], revision=case["revision"], policy=case["policy"],
                    observed_at=case["at"], expires_at=case["at"]+900, model_version=VERSION,
                    fit_before=self.cutoff, training_groups=self.n, baseline=base,
                    baseline_unit="minutes" if self.duration else "flag" if self.task=="machine-age" else "order",
                    candidate=prediction, unit="minutes" if self.duration else "score_0_1",
                    evidence_fields=["kind", *self.fields], reason=reason,
                    advisory_only=True, deployment="hold")


def current(result, case, now):
    """Filter stale or cross-scope records again immediately before rendering."""
    return (type(result) is dict and type(case) is dict and type(now) is int
            and result.get("schema") == "sovia.ops/1"
            and result.get("deployment") == "hold" and result.get("task") in ONLINE
            and result.get("advisory_only") is True and result.get("model_version") == VERSION
            and all(k in case and result.get(k) == case[k] for k in (*SCOPE, "case_id", "revision"))
            and type(case.get("at")) is int and result.get("observed_at") == case["at"]
            and result.get("expires_at") == case["at"]+900 and case["at"] <= now < case["at"]+900)


def build(request, cutoff, exclude):
    check(type(request["enabled"]) is bool, "invalid_enabled")
    version = label(request["version"])
    age = count(request["now"], cutoff, MAX_TIME) - cutoff
    fit = request["enabled"] and version == VERSION and age < 900
    return Advisor(request["training"], request["scope"], cutoff, fit=fit, exclude=exclude)


def advise(request):
    keys(request, "schema", "scope", "training", "case", "now", "enabled", "version")
    check(request["schema"] == "sovia.ops/1", "unsupported_schema")
    scope = request["scope"]
    validate_scope(scope)
    check(scope["task"] in ONLINE, "offline_only")
    case = request["case"]
    check(scope_of(case) == scope_of(scope), "scope_mismatch")
    validate_case(case, scope["task"])
    engine = build(request, case["at"], {case["group"]})
    return engine.score(case, request["now"], request["enabled"], request["version"])

def review_impact(request):
    """Compare thresholds at one snapshot. The first threshold is the reference."""
    keys(request, "schema", "scope", "training", "cases", "thresholds", "now", "enabled", "version")
    check(request["schema"] == "sovia.review/1", "unsupported_schema")
    scope = request["scope"]
    validate_scope(scope)
    check(scope["task"] == "nebius", "review_only")
    limits = request["thresholds"]
    check(type(limits) is list and 2 <= len(limits) <= 8, "invalid_thresholds")
    check(len({count(v, 1) for v in limits}) == len(limits), "duplicate_threshold")
    cases = request["cases"]
    check(type(cases) is list and 1 <= len(cases) <= 512, "invalid_batch")
    ids, groups, times = set(), set(), set()
    for item in cases:
        keys(item, "case", "amount")
        count(item["amount"])
        c = item["case"]
        check(scope_of(c) == scope_of(scope), "scope_mismatch")
        validate_case(c, "nebius")
        ids.add(c["case_id"])
        groups.add(c["group"])
        times.add(c["at"])
    check(len(ids) == len(groups) == len(cases), "duplicate_case_or_group")
    check(len(times) == 1, "mixed_snapshot")
    cutoff = times.pop()
    check(count(request["now"], cutoff, MAX_TIME) < cutoff + 900, "expired")
    engine = build(request, cutoff, groups)
    scored = [(item["amount"], engine.score(item["case"], request["now"],
                                            request["enabled"], request["version"]))
              for item in cases]
    results = []
    for limit in limits:
        batch = [s for amount,s in scored if amount >= limit]
        minutes = dict(fixed5=5*len(batch), by_kind=sum(s["baseline"] for s in batch),
                       shadow=round(sum(s["baseline"] if s["candidate"] is None else s["candidate"]
                                        for s in batch), 6))
        reference = results[0]["minutes"] if results else minutes
        results.append(dict(threshold=limit, reviews=len(batch), minutes=minutes,
                            delta_minutes={k:round(v-reference[k],6) for k,v in minutes.items()},
                            fallback=dict(Counter(s["reason"] for s in batch if s["reason"]))))
    return dict(scope, schema="sovia.review/1", advisory_only=True, deployment="hold",
                observed_at=cutoff, expires_at=cutoff+900, model_version=VERSION,
                snapshots=[dict(case_id=s["case_id"], revision=s["revision"]) for _,s in scored],
                comparisons=results)
