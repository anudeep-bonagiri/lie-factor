"""The few statistics the paper uses, written out so they can be read."""
import numpy as np

SEED, DRAWS = 20261224, 10_000


def auc(score, good):
    """Chance that a random accepted case scores higher than a random rejected one. Ties count half."""
    score, good = np.asarray(score, float), np.asarray(good, bool)
    a, b = int(good.sum()), int((~good).sum())
    if not a or not b:
        return float("nan")
    _, inv, n = np.unique(score, return_inverse=True, return_counts=True)
    rank = (np.cumsum(n) - (n - 1) / 2)[inv]
    return float((rank[good].sum() - a * (a + 1) / 2) / (a * b))


def resample(f, n, groups=None, draws=DRAWS, seed=SEED):
    """Middle 95% of f(row numbers) over resamples of the rows, or of whole groups of rows when groups are given."""
    rng, out = np.random.default_rng(seed), []
    if groups is None:
        for _ in range(draws):
            out.append(f(rng.integers(0, n, n)))
    else:
        groups = np.asarray(groups)
        sets = [np.flatnonzero(groups == g) for g in np.unique(groups)]
        for _ in range(draws):
            out.append(f(np.concatenate([sets[i] for i in rng.integers(0, len(sets), len(sets))])))
    return [float(x) for x in np.nanpercentile(np.array(out, float), [2.5, 97.5], axis=0).T.ravel()]


def wilson(k, n, z=1.959964):
    if not n:
        return [float("nan")] * 2
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return [mid - half, mid + half]


def within(score, good, key):
    """The same score, comparing only pairs that share a key (same month, same repository, same person)."""
    score, good, key = np.asarray(score, float), np.asarray(good, bool), np.asarray(key, str)
    top = pairs = 0
    for k in np.unique(key):
        m = key == k
        n = int(good[m].sum()) * int((~good[m]).sum())
        if n:
            top, pairs = top + auc(score[m], good[m]) * n, pairs + n
    return dict(score=float(top / pairs), pairs=int(pairs)) if pairs else None
