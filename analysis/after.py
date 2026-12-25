"""Numbers added after the second set was opened. The paper marks each one as such.  python analysis/after.py -> results/after.json"""
import json
import numpy as np
import ledger, rules
from run import plain_click, share
from stats import DRAWS, SEED, auc, resample


def cases(repos):
    rows = [r for repo in repos for r in ledger.load(repo)]
    return rows, [r for r in rows if rules.accepted(r, "main") is not None]


def arrays(rows):
    return np.array([r["confidence"] for r in rows]), np.array([rules.accepted(r, "main") for r in rows], bool)


def difference(a, b):
    """Score of b minus score of a, two separate groups of cases, each resampled on its own."""
    (ca, oa), (cb, ob) = arrays(a), arrays(b)
    rng, out = np.random.default_rng(SEED), []
    for _ in range(DRAWS):
        i, j = rng.integers(0, len(oa), len(oa)), rng.integers(0, len(ob), len(ob))
        out.append(auc(cb[j], ob[j]) - auc(ca[i], oa[i]))
    return dict(difference=auc(cb, ob) - auc(ca, oa), range=[float(x) for x in np.nanpercentile(out, [2.5, 97.5])])


all_first, first = cases(ledger.FIRST)
all_second, second = cases(ledger.SECOND)
conf, ok = arrays(first)
conf2, ok2 = arrays(second)
out = {}

start = min(r["autoClosedAt"] for r in all_first if rules.proposal(r) and "autoClosedAt" in r)
when = lambda r: r.get("closedAt", r.get("dismissedAt"))
out["second_minus_first"] = difference(first, second)
out["after_minus_before"] = difference([r for r in first if when(r) < start], [r for r in first if when(r) >= start])

# Could five rejected cases land this low in the second set by luck alone? Shuffle who was accepted.
rng, seen = np.random.default_rng(SEED), auc(conf2, ok2)
out["second_shuffle"] = dict(score=seen, draws=100_000, as_high=(np.array([auc(conf2, rng.permutation(ok2)) for _ in range(100_000)]) >= seen - 1e-12).mean())

confirmed = [r for r in first if r.get("verifyVerdict") == "confirmed"]
c, o = arrays(confirmed)
out["agent_among_confirmed"] = dict(cases=len(o), agent=auc(c, o), range=resample(lambda i: auc(c[i], o[i]), len(o)))

clear = [r for r in first if not plain_click(r)]
c, o = arrays(clear)
out["bar_no_plain_click"] = dict(below=share(o[c < .9]), at_or_above=share(o[c >= .9]), top=share(o[c >= .95]),
                                 confirmed=share(np.array([x for r, x in zip(clear, o) if r.get("verifyVerdict") == "confirmed"])))

# The bot closes only what the second reviewer confirmed (three records were judged again later and changed). Count every one as accepted and see what moves.
bot = [r for r in all_first if rules.proposal(r) and "autoClosedAt" in r]
cb = np.concatenate([conf, [r["confidence"] for r in bot]]); ob = np.concatenate([ok, np.ones(len(bot), bool)])
out["bot_closes_as_accepted"] = dict(cases=len(ob), added=len(bot), still_confirmed=sum(r.get("verifyVerdict") == "confirmed" for r in bot), agent=auc(cb, ob))

who = np.array([r["person"] for r in first])
drop = [auc(conf[who != p], ok[who != p]) for p in np.unique(who)]
out["leave_one_person_out"] = dict(people=len(drop), low=min(drop), high=max(drop))
top = np.sort(np.unique(who, return_counts=True)[1])[::-1]
out["people"] = dict(count=len(top), top_five_share=float(top[:5].sum() / top.sum()))


def half_width(refused, a=.57, accepted_per_refused=4):
    """Hanley and McNeil's formula: how wide the 95% range is for a given number of refused cases."""
    n, m, q1, q2 = refused * accepted_per_refused, refused, a / (2 - a), 2 * a * a / (1 + a)
    return 1.96 * ((a * (1 - a) + (n - 1) * (q1 - a * a) + (m - 1) * (q2 - a * a)) / (n * m)) ** .5


out["half_width"] = {str(m): half_width(m) for m in (5, 25, 50, 100, 200, 330)}
out["curve"] = [dict(bar=b / 100, kept=int((conf >= b / 100 - 1e-9).sum()), share_kept=float((conf >= b / 100 - 1e-9).mean()),
                     accepted=float(ok[conf >= b / 100 - 1e-9].mean())) for b in range(62, 100)]
out["marks"] = [dict(confidence=float(v), accepted=int(ok[conf == v].sum()), rejected=int((~ok[conf == v]).sum())) for v in np.unique(conf)]
out["marks_second"] = [dict(confidence=float(v), accepted=int(ok2[conf2 == v].sum()), rejected=int((~ok2[conf2 == v]).sum())) for v in np.unique(conf2)]
(ledger.ROOT / "results" / "after.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps({k: v for k, v in out.items() if k not in ("curve", "marks")}, indent=1, default=float))
