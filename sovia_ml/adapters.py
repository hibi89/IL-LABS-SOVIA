"""Small synthetic case adapters. No connector or write capability."""
from .core import check, count, keys, label, monday, predict, series

METRICS = {
    "machine-age": "pending_reviews",
    "twilio": "correction_calls",
    "arbitrum": "allocation_reviews",
    "traceback": "ambiguous_retries",
    "twin": "failed_replays",
}


def distinct(ranges):
    # Inclusive intervals, all supplied by the caller in the same stock namespace.
    spans = []
    for pair in ranges:
        if pair is None:
            continue
        check(type(pair) is list and len(pair) == 2, "invalid_range")
        start = count(pair[0], 1)
        spans.append((start, count(pair[1], start)))
    total = stop = 0
    for start, end in sorted(spans):
        total += max(0, end - max(stop, start-1))
        stop = max(end, stop)
    return total


def supply(data, target):
    keys(data, "history", "namespace", "quantity", "base", "alternatives")
    quantity = count(data["quantity"], 1)
    keys(data["base"], "A", "B")
    base = list(data["base"].values())
    check(None not in base, "missing_base_evidence")
    options = data["alternatives"]
    check(type(options) is list and 1 <= len(options) <= 16, "invalid_alternatives")
    capacities = {"base": distinct(base)}
    unknown = []
    for option in options:
        keys(option, "id", "C")
        name = label(option["id"])
        check(name not in capacities, "duplicate_scenario")
        capacities[name] = distinct(base + [option["C"]])
        if option["C"] is None:
            unknown.append(name)
    return dict(metric="units", namespace=label(data["namespace"]), requested=quantity,
                known_distinct=capacities, missing_c=unknown,
                evidence_gap={k: max(0, quantity-v) for k, v in capacities.items()},
                outlook=predict(series(data["history"], target), capacities))


def policy(data, target):
    keys(data, "purchases", "thresholds", "minutes_per_review", "history", "review_capacity")
    purchases = data["purchases"]
    check(type(purchases) is list and 1 <= len(purchases) <= 500, "invalid_purchases")
    thresholds = data["thresholds"]
    check(type(thresholds) is list and 2 <= len(thresholds) <= 8, "invalid_thresholds")
    limits = [count(n, 1) for n in thresholds]
    check(len(set(limits)) == len(limits), "duplicate_threshold")
    minutes = count(data["minutes_per_review"], 1, 1440)
    done, pending = {}, []
    for p in purchases:
        keys(p, "id", "amount", "state")
        key = label(p["id"])
        check(key not in done and key not in pending, "duplicate_purchase")
        amount = count(p["amount"])
        check(p["state"] in ("closed", "pending"), "invalid_state")
        if p["state"] == "pending":
            pending.append(key)
        else:
            done[key] = amount
    rows = []
    for threshold in limits:
        ids = [key for key, amount in done.items() if amount >= threshold]
        if not rows:
            baseline = len(ids)
        rows.append(dict(threshold=threshold, matched=ids, reviews=len(ids),
                         delta_minutes=(len(ids)-baseline)*minutes))
    # The closed sample is a what-if replay. Only the baseline has a weekly history.
    return dict(metric="reviews", replay=rows, pending=pending, minutes_assumed=minutes,
                outlook=predict(series(data["history"], target),
                                {"current_policy": count(data["review_capacity"])}))


def analyze(req):
    keys(req, "schema", "case_id", "revision", "profile", "target_week", "data")
    check(req["schema"] == "sovia.ml/1", "unsupported_schema")
    profile = label(req["profile"])
    result = dict(schema="sovia.ml/1", case_id=label(req["case_id"]),
                  revision=count(req["revision"], 1), profile=profile,
                  target_week=req["target_week"], advisory_only=True)
    target = monday(req["target_week"])
    data = req["data"]
    if profile == "cognizant":
        detail = supply(data, target)
    elif profile == "nebius":
        detail = policy(data, target)
    else:
        check(profile in METRICS, "unknown_profile")
        keys(data, "history", "capacities")
        check(type(data["capacities"]) is dict and 1 <= len(data["capacities"]) <= 16,
              "invalid_capacities")
        caps = {label(k): count(v) for k, v in data["capacities"].items()}
        detail = dict(metric=METRICS[profile], outlook=predict(series(data["history"], target), caps))
    result.update(detail)
    return result

