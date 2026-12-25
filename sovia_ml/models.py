"""Small deterministic estimators for local replay, Python standard library only."""
from math import exp
from statistics import mean, median, pstdev


def dot(weights, row):
    return sum(a*b for a, b in zip(weights, row))


def sigmoid(z):
    return 1 / (1 + exp(-max(-35, min(z, 35))))


def weighted_median(pairs):
    half = sum(w for _, w in pairs) / 2
    cumulative = 0
    for value, weight in sorted(pairs):
        cumulative += weight
        if cumulative >= half:
            return value
    return 0.0


def lad(x, y):
    """Minimize absolute residuals by cyclic weighted median coordinate updates."""
    w = [median(y)] + [0.0] * (len(x[0])-1)
    residual = [value-w[0] for value in y]
    for _ in range(40):
        largest = 0
        for j in range(len(w)):
            pairs = [(err/row[j], abs(row[j])) for row, err in zip(x, residual)
                     if abs(row[j]) > 1e-9]
            change = weighted_median(pairs)
            largest = max(largest, abs(change))
            w[j] += change
            residual = [err-change*row[j] for row, err in zip(x, residual)]
        if largest < 1e-6:
            break
    return w


def logistic(x, y):
    """Batch logistic regression with L2 penalty, leaving the intercept free."""
    w = [0.0] * len(x[0])
    step = 1 / (0.25 * mean(dot(row, row) for row in x) + 0.01)
    for _ in range(180):
        gradient = [0.0] * len(w)
        for row, value in zip(x, y):
            diff = sigmoid(dot(w, row)) - value
            for j, f in enumerate(row):
                gradient[j] += diff*f
        for j, grad in enumerate(gradient):
            w[j] -= step*(grad/len(x) + (0.01*w[j] if j else 0))
    return w


class Estimator:
    def __init__(self, rows, y, duration):
        self.duration = duration
        self.center = [mean(col) for col in zip(*rows)]
        self.scale = [pstdev(col) or 1 for col in zip(*rows)]
        design = [self.transform(row) for row in rows]
        self.weights = (lad if duration else logistic)(design, y)

    def transform(self, row):
        return [1.0] + [(v-c)/s for v,c,s in zip(row, self.center, self.scale)]

    def score(self, row):
        result = dot(self.weights, self.transform(row))
        return max(0, result) if self.duration else sigmoid(result)

