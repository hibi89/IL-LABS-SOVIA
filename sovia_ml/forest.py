"""Small deterministic ensemble of randomized regression trees."""
from random import Random
from statistics import median, fmean


def _grow(x, y, indices, rng, depth):
    # Squared-error split ranking, median terminal prediction for robustness.
    n = len(indices)
    leaf = median(y[i] for i in indices)
    if depth == 0 or n < 12:
        return leaf
    total = sum(y[i] for i in indices)
    best, split = 0, None
    for feature in range(len(x[0])):
        # Candidate thresholds depend on features only.
        cuts = {x[i][feature] for i in rng.choices(indices,k=4)}
        for cut in sorted(cuts):
            left = [i for i in indices if x[i][feature] <= cut]
            a = len(left)
            if min(a, n-a) < 5:
                continue
            subtotal = sum(y[i] for i in left)
            gain = subtotal**2/a + (total-subtotal)**2/(n-a) - total**2/n
            if gain > best+1e-8:
                best, split = gain, (feature,cut,left)
    if split is None:
        return leaf
    feature,cut,left = split
    right = [i for i in indices if x[i][feature] > cut]
    return (feature,cut,_grow(x,y,left,rng,depth-1),_grow(x,y,right,rng,depth-1))


def _predict(tree,x):
    while isinstance(tree,tuple):
        f,c,left,right = tree
        tree = left if x[f] <= c else right
    return tree


class MedianForest:
    def __init__(self, x, y):
        rng = Random(349)
        self.trees = [_grow(x,y,rng.sample(range(len(y)),k=int(.9*len(y))),rng,7)
                      for _ in range(12)]

    def score(self, x):
        return fmean(_predict(tree,x) for tree in self.trees)
