"""Read one expected prediction from its complete delivery history, fail closed."""
import json
from pathlib import Path
import re

VERSION = "prediction/1"
MODEL = "ops-1"
TARGET = "review_duration"
IDENTITY = ("event_id", "run_id", "case_id", "tenant_alias", "observed_at",
            "source_kind", "input_version", "policy_version", "build_ref")
FIELDS = (*IDENTITY, "schema_version", "model_version", "feature_cutoff", "target",
          "baseline", "estimate", "unit", "expires_at", "abstain_reason")
REASONS = {"insufficient_history", "disabled", "version_mismatch", "seen_group",
           "missing_feature", "new_kind", "outside_training_range", "fit_failed", "model_failure"}


def require(ok):
    if not ok:
        raise ValueError("invalid_prediction")


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs))
    return data


def load(path):
    with Path(path).open("rb") as stream:
        data = stream.read(65537)
    require(len(data) <= 65536)
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)


def identity(expected):
    require(type(expected) is dict and set(expected) == set(IDENTITY))
    for key in IDENTITY:
        v = expected[key]
        if key in ("input_version", "observed_at"):
            require(type(v) is int and 0 < v <= (4102444800 if key == "observed_at" else 10**9))
        else:
            require(type(v) is str and re.fullmatch("[a-zA-Z0-9_-]{1,64}",v))
    require(expected["source_kind"] in ("observed", "synthetic"))


def validate(record, expected):
    identity(expected)
    require(type(record) is dict and set(record) == set(FIELDS))
    actual = {k:record[k] for k in IDENTITY}
    identity(actual)
    require(actual == expected)
    require(record["schema_version"] == VERSION and record["model_version"] == MODEL)
    require(record["unit"] == "minutes" and record["target"] == TARGET)
    t = expected["observed_at"]
    require(type(record["feature_cutoff"]) is int and 0 < record["feature_cutoff"] <= t)
    require(type(record["expires_at"]) is int and record["expires_at"] == t+900)
    for k in ("baseline","estimate"):
        v = record[k]
        if k == "estimate" and v is None:
            require(type(record["abstain_reason"]) is str and record["abstain_reason"] in REASONS)
        else:
            require(type(v) in (float,int) and 0 <= v <= 1000000)
            if k == "estimate":
                require(record["abstain_reason"] is None)


def inspect(records, expected, now):
    """Caller supplies all deliveries of one event, including previously seen copies."""
    summary = dict(status="unknown", verification="unknown", deployment="hold",
                   advisory_only=True, baseline=None, estimate=None, unit="minutes")
    try:
        identity(expected)
        require(type(now) is int and now > 0)
        require(type(records) is list and len(records) <= 128)
        if not records:
            return summary
        for r in records:
            validate(r, expected)
        first = records[0]
        if any(r != first for r in records[1:]):
            return dict(summary, status="conflict")
        if not first["observed_at"] <= now < first["expires_at"]:
            return dict(summary, status="stale")
        return dict(summary, status="abstained" if first["estimate"] is None else "preview",
                    baseline=first["baseline"], estimate=first["estimate"],
                    abstain_reason=first["abstain_reason"], duplicates=len(records)-1)
    except ValueError:
        return dict(summary, status="quarantined")
