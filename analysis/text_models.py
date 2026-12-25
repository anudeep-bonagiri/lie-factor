"""The text test of docs/AFTER_PLAN.md: learn from earlier decisions, score later ones, compare with the agent's own number.
analysis/after.py calls result(). It needs .raw/text/cases.jsonl (analysis/text.py) and vectors.npy and yes.json (analysis/text_gpu.py)."""
import json
import numpy as np
import ledger
from run import share
from stats import auc, resample, within

HOME = ledger.ROOT / ".raw" / "text"
CUT, MONTHS = "2026-10-01", ["2026-09", "2026-10", "2026-11", "2026-12"]
PENALTIES = [.01, .1, 1, 10, 100]
KINDS = ["duplicate", "fixed", "judgement"]
NEEDED = ("cases.jsonl", "vectors.npy", "yes.json", "counts.json")


def ready():
    return all((HOME / f).exists() for f in NEEDED)


def logistic(penalty):
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(C=penalty, max_iter=5000)


def fit(kind, X, texts, ok, learn, order):
    """Returns a function that scores any rows. The penalty is picked on three forward steps inside the learning cases."""
    from sklearn.feature_extraction.text import TfidfVectorizer

    def prepare(rows):
        if kind != "words": return lambda i: X[i]
        v = TfidfVectorizer(ngram_range=(1, 2), min_df=5, sublinear_tf=True).fit([texts[j] for j in rows])
        return lambda i: v.transform([texts[j] for j in i])

    learn = learn[np.argsort(order[learn], kind="stable")]
    quarters, tried = np.array_split(learn, 4), {c: [] for c in PENALTIES}
    for step in (1, 2, 3):
        past, coming = np.concatenate(quarters[:step]), quarters[step]
        f = prepare(past); a, b = f(past), f(coming)
        for c in PENALTIES:
            tried[c].append(auc(logistic(c).fit(a, ok[past]).predict_proba(b)[:, 1], ok[coming]))
    best = max(PENALTIES, key=lambda c: (round(np.mean(tried[c]), 6), -c))
    f = prepare(learn); model = logistic(best).fit(f(learn), ok[learn])
    return (lambda i: model.predict_proba(f(i))[:, 1]), best


def compare(scores, conf, ok, who=None, key=None):
    """Every model against the agent's number on the same cases. With a key, only pairs that share it are compared."""
    one = auc if key is None else None
    names = list(scores)
    def f(i):
        s = one or (lambda x, o: (within(x, o, key[i]) or dict(score=np.nan))["score"])
        base = s(conf[i], ok[i]); got = [s(scores[n][i], ok[i]) for n in names]
        return [base, *got, *[g - base for g in got]]
    point, r = f(np.arange(len(ok))), resample(f, len(ok))
    by_person = resample(f, len(ok), who) if who is not None else None
    pick = lambda q, k: q[2 * k:2 * k + 2]
    out = dict(cases=len(ok), accepted=int(ok.sum()), rejected=int((~ok).sum()), agent=point[0], agent_range=pick(r, 0), models={})
    for k, n in enumerate(names, 1):
        m = out["models"][n] = dict(score=point[k], range=pick(r, k), lead=point[k + len(names)], lead_range=pick(r, k + len(names)))
        if by_person: m.update(range_people=pick(by_person, k), lead_range_people=pick(by_person, k + len(names)))
    return out


def groups(p, ok, n=5):
    """Five groups from least to most sure, as equal as ties allow: cases with the same score stay together."""
    _, at, many = np.unique(p, return_inverse=True, return_counts=True)
    middle = (np.cumsum(many) - many / 2)[at]
    g = np.minimum((n * middle / len(p)).astype(int), n - 1)
    return [dict(mean=float(p[g == k].mean()), **share(ok[g == k])) for k in range(n) if (g == k).any()]


def result(first_auto_close):
    cases = [json.loads(line) for line in (HOME / "cases.jsonl").read_text().splitlines()]
    said, V = json.loads((HOME / "yes.json").read_text()), np.load(HOME / "vectors.npy").astype(float)
    assert len(cases) == len(V) == len(said["yes"])
    col = lambda k: np.array([c[k] for c in cases])
    texts, conf, reviewed, decided, first, idle = col("text"), col("confidence"), col("reviewed"), col("decided"), col("set") == "first", col("idle")
    who = np.array([-1 if c["person"] is None else c["person"] for c in cases])
    kind, yes = np.array([str(c["kind"]) for c in cases]), np.array(said["yes"])
    K = np.array([[k == x for x in KINDS] for k in kind], float)
    label = {rule: np.array([c[rule] is True for c in cases]) for rule in ("main", "strict")}
    known = {rule: np.array([c[rule] is not None for c in cases]) for rule in ("main", "strict")}

    def learned(rule, start):
        """The three models that learn, from first-set cases decided before a date."""
        rows = np.flatnonzero(first & known[rule] & (decided < start))
        out, picked = {}, {}
        for name, how, X in (("vectors", "vectors", V), ("words", "words", None), ("reason", "reason", K)):
            out[name], picked[name] = fit(how, X, texts, label[rule], rows, decided)
        return out, picked, rows

    def scored(models, i):
        return {**{n: f(i) for n, f in models.items()}, "asked": yes[i]}

    models, picked, rows = learned("main", CUT)
    ok = label["main"]
    t = np.flatnonzero(first & known["main"] & (reviewed >= CUT))
    s = scored(models, t)
    out = dict(cut=CUT, learn=dict(cases=len(rows), accepted=int(ok[rows].sum()), rejected=int((~ok[rows]).sum())), penalty=picked,
               left_out=int((first & known["main"] & (reviewed < CUT) & (decided >= CUT)).sum()), text=json.loads((HOME / "counts.json").read_text()),
               asked={k: v for k, v in said.items() if k not in ("yes", "seconds")}, test=compare(s, conf[t], ok[t], who[t]))

    # Not in the plan, added after the run: does the main model's score hang on the penalty that was picked?
    out["any_penalty"] = [auc(logistic(c).fit(V[rows], ok[rows]).predict_proba(V[t])[:, 1], ok[t]) for c in PENALTIES]

    p = s["vectors"]
    out["calibration"] = dict(model=groups(p, ok[t]), model_over=float(p.mean() - ok[t].mean()), agent_over=float(conf[t].mean() - ok[t].mean()),
                              agent=groups(conf[t], ok[t]))
    many = int((conf[t] >= .95).sum())
    def same_number(i):
        c, q, o = conf[t][i], p[i], ok[t][i]; n = int((c >= .95).sum())
        return o[np.argsort(-q, kind="stable")[:n]].mean() - o[c >= .95].mean() if n else np.nan
    out["same_number"] = dict(kept=many, agent=share(ok[t][conf[t] >= .95]), model=share(ok[t][np.argsort(-p, kind="stable")[:many]]),
                              gain=float(same_number(np.arange(len(t)))), gain_range=resample(same_number, len(t)))

    part = lambda m: compare({n: x[m] for n, x in s.items()}, conf[t][m], ok[t][m])
    out["checks"] = {"same kind of reason": compare({n: x for n, x in s.items() if n != "reason"}, conf[t], ok[t], key=kind[t]), "plain clicks out": part(~idle[t]),
                     "before automatic closing": part(decided[t] < first_auto_close), "after automatic closing": part(decided[t] >= first_auto_close)}
    strict, _, _ = learned("strict", CUT)
    ts = np.flatnonzero(first & known["strict"] & (reviewed >= CUT))
    out["checks"]["strict"] = compare(scored(strict, ts), conf[ts], label["strict"][ts])
    ids, collect = [], {}
    for month in MONTHS:
        i = np.flatnonzero(first & known["main"] & np.char.startswith(reviewed, month))
        ids.append(i)
        for n, x in scored(learned("main", month + "-01")[0], i).items(): collect.setdefault(n, []).append(x)
    i = np.concatenate(ids)
    out["checks"]["month by month"] = compare({n: np.concatenate(x) for n, x in collect.items()}, conf[i], ok[i], key=reviewed[i].astype("<U7"))

    two = np.flatnonzero(~first & known["main"])
    out["second"] = compare(scored(models, two), conf[two], ok[two], who[two])
    out["second"]["reviewed_after_the_cut"] = dict(cases=int((reviewed[two] >= CUT).sum()), rejected=int(((reviewed[two] >= CUT) & ~ok[two]).sum()))
    everyone = np.concatenate([t, two])
    (HOME / "scores.json").write_text(json.dumps([dict(id=cases[j]["id"], **{n: float(x[k]) for n, x in scored(models, everyone).items()}) for k, j in enumerate(everyone)]))
    return out
