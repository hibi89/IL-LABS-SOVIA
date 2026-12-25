"""One-week-ahead count forecasts. No persistence, I/O or execution authority."""
from datetime import date, timedelta
from statistics import mean, median
import re


class Invalid(ValueError):
    """Only static messages may be returned to a caller."""


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


def keys(item, *names):
    check(type(item) is dict and set(item) == set(names), "unexpected_or_missing_fields")


def count(value, minimum=0, maximum=1_000_000_000):
    check(type(value) is int and minimum <= value <= maximum, "invalid_integer")
    return value


def label(value):
    check(type(value) is str and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value),
          "invalid_label")
    return value


def monday(value):
    check(type(value) is str, "invalid_week")
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise Invalid("invalid_week") from None
    check(day.isoformat() == value and day.weekday() == 0 and 1970 <= day.year <= 2100,
          "invalid_week")
    return day


def series(history, target):
    check(type(history) is list and len(history) <= 104, "invalid_history")
    values = []
    for i, row in enumerate(history):
        keys(row, "week", "value")
        expected = target - timedelta(weeks=len(history) - i)
        check(monday(row["week"]) == expected, "noncontiguous_or_future_history")
        values.append(count(row["value"]))
    return values


def lag_knn(y):
    """Fit a five-neighbor regressor to all observed lag-4 windows."""
    query = y[-4:]
    neighbors = []
    for t in range(4, len(y)):
        dist = sum(abs(a - b) for a, b in zip(y[t-4:t], query))
        neighbors.append((dist, -t, y[t]))
    return mean(row[2] for row in sorted(neighbors)[:5])


MODELS = {
    "mean4": lambda y: mean(y[-4:]),
    "last": lambda y: y[-1],
    "lag4": lambda y: y[-4],
    "knn5": lag_knn,
}


def choose(y):
    # Reserve the final eight weeks exclusively for estimating error scenarios.
    cut = len(y) - 8
    mae = {}
    for name, model in MODELS.items():
        mae[name] = mean(abs(model(y[:t]) - y[t]) for t in range(cut-8, cut))
    best = min(mae, key=mae.get)
    # Tiny apparent improvements do not justify switching.
    if mae[best] >= 0.95 * mae["mean4"]:
        best = "mean4"
    return best, mae


def anomaly(y):
    past = y[-13:-1]
    center = median(past)
    mad = median(abs(v - center) for v in past)
    deviation = abs(y[-1] - center)
    limit = max(3, 3 * 1.4826 * mad)
    return dict(observed=y[-1], median=center, mad=mad, threshold=limit,
                flag=deviation > limit)


def predict(values, capacities):
    if len(values) < 28:
        return {"status": "insufficient_history", "required": 28, "received": len(values)}
    best, scores = choose(values)
    model = MODELS["mean4"]
    forecast = model(values)
    residuals = [values[t] - model(values[:t]) for t in range(len(values)-8, len(values))]
    samples = [max(0, forecast + err) for err in residuals]
    scenarios = []
    for name, capacity in capacities.items():
        excess = [max(v - capacity, 0) for v in samples]
        scenarios.append(dict(id=name, capacity=capacity, point_gap=max(0, forecast-capacity),
                              exceedances=sum(x > 0 for x in excess), samples=len(samples),
                              mean_excess=round(mean(excess), 4)))
    return dict(status="estimated", forecast=forecast, model="mean4",
                challenger=dict(model=best, forecast=MODELS[best](values), applied=False),
                selection_mae=scores, residuals=residuals, anomaly=anomaly(values),
                scenarios=scenarios)

