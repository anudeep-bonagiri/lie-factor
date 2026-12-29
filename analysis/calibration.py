"""How far the agent's number is from what people did, and what a team can do with it instead.  python analysis/calibration.py -> results/calibration.json

Added on 2026-12-26, after every other result was known. Nothing here was planned before the data was seen, and the paper marks each number from it.
The definitions of a decision and of accepted are the frozen ones in analysis/rules.py.
"""
import json, re, warnings
import numpy as np
from scipy.stats import beta, binom
from sklearn.linear_model import LogisticRegression
import ledger, rules
from run import plain_click
from stats import DRAWS, SEED, auc, resample

BINS, BAR = 15, .9
when = lambda r: r.get("closedAt", r.get("dismissedAt"))


def groups(rows):
    """One label per case. Two cases share a label when the ledger ties them to the same original issue or to the same fixing commit, directly or through a third."""
    up = {}

    def top(x):
        up.setdefault(x, x)
        while up[x] != x:
            up[x] = up[up[x]]; x = up[x]
        return x

    for r in rows:
        me = (r["repo"], r["number"]); top(me)
        for issue, repo in (("closedDuplicateOf", "closedDuplicateOfRepo"), ("verifyCanonical", "verifyCanonicalRepo")):
            if issue in r:
                up[top(me)] = top((r.get(repo, r["repo"]), int(re.sub(r".*#", "", str(r[issue])))))
        if "fixedSha" in r:
            up[top(me)] = top(("commit", r["fixedSha"][:10]))
    names = {}
    return np.array([names.setdefault(top((r["repo"], r["number"])), len(names)) for r in rows])


def bins(c, m=BINS):
    """Equal steps of the stated number, closed on the right: ((k-1)/m, k/m]."""
    return np.ceil(np.round(np.asarray(c) * m, 9)).astype(int)


def ece(c, y, label=None):
    """Expected calibration error: the mean distance between what was said and what happened, over bins weighted by their cases."""
    b = bins(c) if label is None else label
    n = np.bincount(b); keep = n > 0
    return float(np.abs(np.bincount(b, c)[keep] - np.bincount(b, y)[keep]).sum() / len(c))


def equal_count(c, m=10):
    """Bin labels with about the same number of cases in each."""
    out = np.empty(len(c), int)
    for k, i in enumerate(np.array_split(np.argsort(c, kind="stable"), m)): out[i] = k
    return out


def brier(c, y):
    """The Brier score and Murphy's three parts over the distinct stated values: score = reliability - resolution + uncertainty."""
    _, v = np.unique(c, return_inverse=True)
    n = np.bincount(v); said, did = np.bincount(v, c) / n, np.bincount(v, y) / n; base = y.mean()
    return float(np.mean((c - y) ** 2)), float((n * (said - did) ** 2).sum() / len(c)), float((n * (did - base) ** 2).sum() / len(c)), float(base * (1 - base))


def low_limit(k, n): return float(beta.ppf(.05, k, n - k + 1)) if k else 0.   # Clopper and Pearson, one side, 95%
def high_limit(k, n): return float(beta.ppf(.95, k + 1, n - k)) if k < n else 1.


def calibration(c, y, issue, who):
    s, rel, res, unc = brier(c, y)
    rng = np.random.default_rng(SEED)
    perfect = np.percentile([ece(c, (rng.random(len(c)) < c).astype(float)) for _ in range(DRAWS)], [2.5, 97.5])  # an agent whose number is exactly right, on the same stated values
    luck = np.mean([brier(c, rng.permutation(y))[2] for _ in range(1000)])

    def f(i):
        b = brier(c[i], y[i])
        return ece(c[i], y[i]), b[0], 1 - b[0] / b[3] if b[3] else np.nan, auc(c[i], y[i] > 0)

    by_issue, by_person = resample(f, len(c), issue), resample(f, len(c), who)
    out = dict(cases=len(c), issues=int(issue.max() + 1), stated=float(c.mean()), accepted=float(y.mean()), ece=ece(c, y), ece_ten_equal_count=ece(c, y, equal_count(c)), ece_if_perfect=[float(x) for x in perfect],
               brier=s, reliability=rel, resolution=res, uncertainty=unc, resolution_by_luck=float(luck), skill=1 - s / unc, agent=auc(c, y > 0))
    for k, name in enumerate(("ece", "brier", "skill", "agent")):
        out[name + "_range"], out[name + "_range_people"] = by_issue[2 * k:2 * k + 2], by_person[2 * k:2 * k + 2]
    return out


def diagram(c, y, issue):
    """One point per bin, with the range from resampling the issues."""
    b, out = bins(c), []
    for k in np.unique(b):
        i = b == k
        out.append(dict(low=(k - 1) / BINS, high=k / BINS, n=int(i.sum()), accepted=int(y[i].sum()), stated=float(c[i].mean()), share=float(y[i].mean()),
                        range=resample(lambda j, z=y[i]: z[j].mean(), int(i.sum()), issue[i]) if i.sum() > 1 else None))
    return out


def bought(c, y, issue, who, bar):
    """What a bar lets through, and the share of it that people accepted."""
    hi = c >= bar - 1e-9; n, k = int(hi.sum()), int(y[hi].sum())
    f = lambda i: y[i][hi[i]].mean() if hi[i].any() else np.nan
    return dict(bar=bar, n=n, share=n / len(c), accepted=k, rate=k / n if n else None, low=low_limit(k, n) if n else None, high=high_limit(k, n) if n else None,
                range=resample(f, len(c), issue) if n else None, range_people=resample(f, len(c), who) if n else None)


logit = lambda c: np.log(np.clip(c, .01, .99) / (1 - np.clip(c, .01, .99))).reshape(-1, 1)


def forward(rows, c, y, issue, who, first="2026-08"):
    """Each month forecast from the decisions made before it: by the number as stated, by the share accepted so far, and by the number translated on those earlier decisions."""
    month = np.array([when(r)[:7] for r in rows]); said, rate, told, at = [], [], [], []
    for m in sorted(set(month[month >= first])):
        past, now = month < m, np.flatnonzero(month == m)
        fit = LogisticRegression(C=1e6, max_iter=1000).fit(logit(c[past]), y[past])
        said += list(c[now]); rate += [y[past].mean()] * len(now); told += list(fit.predict_proba(logit(c[now]))[:, 1]); at += list(now)
    p, z, g, w = np.array([said, rate, told]), y[at], issue[at], who[at]
    loss = (p - z) ** 2; f = lambda i: (loss[0, i].mean() - loss[1, i].mean(), loss[2, i].mean() - loss[1, i].mean())
    a, b = resample(f, len(z), g), resample(f, len(z), w)
    return dict(first=first, cases=len(z), stated=float(loss[0].mean()), past_rate=float(loss[1].mean()), translated=float(loss[2].mean()),
                stated_minus_rate=f(slice(None))[0], stated_minus_rate_range=a[:2], stated_minus_rate_people=b[:2],
                translated_minus_rate=f(slice(None))[1], translated_minus_rate_range=a[2:], translated_minus_rate_people=b[2:],
                ece_stated=ece(p[0], z), ece_translated=ece(p[2], z))


def months(rows, c, y):
    """The 90% bar month by month of decision: what the whole log so far promised, what the last month alone promised, and what the month gave."""
    month, hi, out = np.array([when(r)[:7] for r in rows]), c >= BAR, {}
    count = lambda i: dict(n=int(i.sum()), accepted=int(y[i].sum()), rate=float(y[i].mean()), low=low_limit(int(y[i].sum()), int(i.sum())), high=high_limit(int(y[i].sum()), int(i.sum()))) if i.any() else None
    names = sorted(set(month))
    for k, m in enumerate(names):
        out[m] = dict(now=count(hi & (month == m)), so_far=count(hi & (month < m)), last=count(hi & (month == names[k - 1])) if k else None)
    return out


def checks(p, target, power=.8, most=50_000):
    """How many random checks until the count settles it 8 times in 10: the 95% limit clears the target (when p is above it) or falls under it (when p is below)."""
    n = np.arange(1, most)
    if p > target: ok = binom.sf(binom.isf(.05, n, target), n, p) >= power       # the lower limit reaches the target when so many would come up less than 1 time in 20 at the target itself
    else: ok = binom.cdf(binom.ppf(.05, n, target) - 1, n, p) >= power           # the same from below for the upper limit
    return int(np.flatnonzero(~ok)[-1] + 2) if ok[-1] else None  # the count after which it never drops back


def in_a_row(target):
    """Agreements in a row, with no disagreement, before the lower limit reaches the target."""
    return next(n for n in range(1, 2000) if low_limit(n, n) >= target)


def main():
    people = {}
    every = {repo: ledger.load(repo, people) for repo in ledger.FIRST + ledger.SECOND}
    use = lambda repos: [r for repo in repos for r in every[repo] if rules.accepted(r, "main") is not None]
    first, second = use(ledger.FIRST), use(ledger.SECOND)
    start = min(r["autoClosedAt"] for r in every[ledger.FIRST[0]] if rules.proposal(r) and "autoClosedAt" in r)
    idle = lambda r: plain_click(r) and "closedByPr" not in r and "closedByCommit" not in r  # GitHub's plain Close button, as in analysis/after.py
    sets = dict(first=first, clear=[r for r in first if not idle(r)], before=[r for r in first if when(r) < start], after=[r for r in first if when(r) >= start], second=second)
    arrays = {k: (np.array([r["confidence"] for r in x]), np.array([rules.accepted(r, "main") for r in x], float), groups(x), np.array([r["person"] if r["person"] is not None else -1 for r in x])) for k, x in sets.items()}
    out = dict(added="2026-12-26", bins=BINS, bar=BAR)
    out["groups"] = {k: dict(cases=len(g), groups=int(g.max() + 1), in_shared=int(sum(n for n in np.bincount(g) if n > 1)), largest=int(np.bincount(g).max())) for k, (_, _, g, _) in arrays.items()}
    out["sets"] = {k: calibration(*a) for k, a in arrays.items()}
    out["diagram"] = {k: diagram(*a[:3]) for k, a in arrays.items()}
    out["bars"] = {k: [bought(*a, round(b, 2)) for b in np.arange(.80, .995, .01)] for k, a in arrays.items()}
    sure = np.array([float(r.get("verifyVerdict") == "confirmed") for r in first])  # the same count for two rules that do not use the number: always, and the second AI confirms
    out["other_rules"] = dict(always=bought(np.ones(len(first)), *arrays["first"][1:], .5), confirmed=bought(sure, *arrays["first"][1:], .5))
    out["better_than_no_bar"] = {}
    for k in ("first", "clear"):  # the share accepted at the bar minus the share accepted with no bar at all
        c, y, g, w = arrays[k]; f = lambda i: y[i][c[i] >= BAR].mean() - y[i].mean()
        out["better_than_no_bar"][k] = dict(points=float(f(np.arange(len(c)))), range=resample(f, len(c), g), range_people=resample(f, len(c), w))
    c, y, g, w = arrays["first"]
    gap = lambda i: y[i][c[i] >= BAR].mean() - y[i][c[i] < BAR].mean()
    out["gap"] = dict(points=float(gap(np.arange(len(c)))), range=resample(gap, len(c), g))
    out["forward"], out["months"] = forward(first, *arrays["first"]), months(first, c, y)
    real = {"vscode_90": out["bars"]["first"][10], "vscode_95": out["bars"]["first"][15], "vscode_99": out["bars"]["first"][19], "always": out["other_rules"]["always"], "confirmed": out["other_rules"]["confirmed"], "clear_90": out["bars"]["clear"][10], "smaller_90": out["bars"]["second"][10]}
    out["checks"] = {k: dict(rate=v["rate"], n=v["n"], low=v["low"], to_settle=checks(v["rate"], BAR)) for k, v in real.items()}
    out["in_a_row"] = {f"{t:.0%}": in_a_row(t) for t in (.80, .85, .90, .95, .99)}
    (ledger.ROOT / "results" / "calibration.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("diagram", "bars")}, indent=1, default=float))


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    main()
