"""Numbers added after the second set was opened. The paper marks each one as such.  python analysis/after.py -> results/after.json"""
import json
import numpy as np
import ledger, rules, text_models
from run import plain_click, share
from stats import DRAWS, SEED, auc, resample


PEOPLE = {}


def cases(repos):
    rows = [r for repo in repos for r in ledger.load(repo, PEOPLE)]
    return rows, [r for r in rows if rules.accepted(r, "main") is not None]


def arrays(rows):
    return np.array([r["confidence"] for r in rows]), np.array([rules.accepted(r, "main") for r in rows], bool)


def bar(conf, ok):
    return dict(below=share(ok[conf < .9]), at_or_above=share(ok[conf >= .9]), top=share(ok[conf >= .95]))


def measure(rows, ok=None):
    """The two main scores and the 90% bar for any group of cases."""
    conf = np.array([r["confidence"] for r in rows])
    ok = np.array([rules.accepted(r, "main") for r in rows], bool) if ok is None else np.array(ok, bool)
    has = np.array([rules.second_score(r) is not None for r in rows], bool)
    c, o = conf[has], ok[has]
    s = np.array([rules.second_score(r) for r in rows if rules.second_score(r) is not None], float)
    r = resample(lambda i: auc(s[i], o[i]) - auc(c[i], o[i]), len(o))
    return dict(cases=len(ok), accepted=int(ok.sum()), rejected=int((~ok).sum()), agent=auc(conf, ok), agent_range=resample(lambda i: auc(conf[i], ok[i]), len(ok)),
                bar=bar(conf, ok), both=dict(cases=len(o), rejected=int((~o).sum()), agent=auc(c, o), second=auc(s, o), lead=auc(s, o) - auc(c, o), lead_range=r))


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

# A close made by merging a fix is also recorded as "completed", and it is no idle click. The frozen check counted those in.
by_fix = lambda r: "closedByPr" in r or "closedByCommit" in r
idle = [r for r in first if plain_click(r) and not rules.accepted(r, "main") and not by_fix(r)]
clear = [r for r in first if not (plain_click(r) and not by_fix(r))]
out["plain_click"] = dict(count=len(idle), closed_by_a_fix=sum(plain_click(r) and by_fix(r) and not rules.accepted(r, "main") for r in first), without=measure(clear),
                          confirmed=share(np.array([rules.accepted(r, "main") for r in clear if r.get("verifyVerdict") == "confirmed"])))

# A team member posted the agent's comment, then a bot closed the issue again. The frozen rule reads those as closed by a bot.
for name, everything, counted in (("bot_reclosed", all_first, first), ("bot_reclosed_second", all_second, second)):
    more = [r for r in everything if rules.proposal(r) and r.get("closerRole") == "bot" and "autoClosedAt" not in r and rules.used_comment(r)]
    ok_all = [rules.accepted(r, "main") for r in counted] + [not rules.reversed_(r) for r in more]
    out[name] = dict(added=len(more), **measure(counted + more, ok_all))

# Two periods, split at the first automatic close.
early, later = [r for r in first if when(r) < start], [r for r in first if when(r) >= start]
out["periods"] = dict(before=bar(*arrays(early)), after=bar(*arrays(later)))
out["second_minus_before"] = difference(early, second)
out["second_auto_closes"] = sum("autoClosedAt" in r for r in all_second)

# The ledger keeps the date of the latest check, which can be a re-check after the person decided. Keep only verdicts dated before.
out["verdict_before"] = dict(rechecked=sum("verifiedAt" in r and r["verifiedAt"] > when(r) for r in first),
                             **measure([r for r in first if "verifiedAt" in r and r["verifiedAt"] <= when(r)]))

seen_first, seen_second = {r["person"] for r in first}, {r["person"] for r in second}
out["second_people"] = dict(count=len(seen_second), also_in_first=len(seen_first & seen_second), repositories=len({r["repo"] for r in second}))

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

# Every record names the version of the prompt that made it. How many proposals sat at 90% or more under each version, and within each kind of reason?
def versions(rows):
    by = {}
    for r in sorted((r for r in rows if rules.proposal(r)), key=lambda r: r["reviewedAt"]):
        by.setdefault(r["policyHash"], []).append(r)
    top = lambda x: dict(proposals=len(x), at_or_above_90=sum(r["confidence"] >= .9 for r in x), share=float(np.mean([r["confidence"] >= .9 for r in x])))
    return [dict(version=v, first=x[0]["reviewedAt"][:10], last=x[-1]["reviewedAt"][:10], **top(x),
                 kinds={k: top(y) for k in ("duplicate", "fixed", "judgement") if (y := [r for r in x if rules.reason(r) == k])}) for v, x in by.items()]


prompts = versions(all_first)
big = [v for v in prompts if v["proposals"] >= 30]  # a share of fewer than 30 says little
last = prompts[-1]["version"]
newest, older = ([r for r in first if when(r) >= start and (r["policyHash"] == last) == new] for new in (True, False))
out["prompts"] = dict(versions=len(prompts), at_least_30=len(big), low=min(big, key=lambda v: v["share"]), high=max(big, key=lambda v: v["share"]),
                      after_bot={k: dict(cases=len(x), rejected=int((~arrays(x)[1]).sum()), agent=auc(*arrays(x)), range=resample(lambda i, a=arrays(x): auc(a[0][i], a[1][i]), len(x)))
                                 for k, x in (("newest", newest), ("older", older))},
                      after_bot_difference=difference(older, newest), all=prompts)
out["engines"] = {e: sum(rules.proposal(r) and r.get("engine") == e for r in all_first) for e in ("copilot", "codex")}
in_december = [r["confidence"] >= .9 for r in all_first if r["reviewedAt"].startswith("2026-12")]
out["december_every_answer"] = dict(answers=len(in_december), share=float(np.mean(in_december)))

# The 90% bar is one choice of several. The same gap at others, with the people resampled.
def gap_at(b):
    hi = conf >= b - 1e-9
    f = lambda i: ok[i][hi[i]].mean() - ok[i][~hi[i]].mean() if 0 < hi[i].sum() < len(i) else np.nan
    return dict(bar=b, below=int((~hi).sum()), share_at_or_above=float(hi.mean()), gap=float(f(np.arange(len(ok)))), range_people=resample(f, len(ok), who))


who = np.array([r["person"] for r in first])
out["gap_by_bar"] = [gap_at(b) for b in (.80, .85, .90, .95)]

# The text test of docs/AFTER_PLAN.md. Its inputs come from a GPU and stay in .raw/, so without them the saved result is kept.
SAVED = ledger.ROOT / "results" / "after.json"
if text_models.ready():
    out["text"] = text_models.result(start)
else:
    out["text"] = json.loads(SAVED.read_text())["text"]
    print("text test: inputs not here, kept the saved result (see analysis/text.py and analysis/text_gpu.py)")
SAVED.write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps({k: v for k, v in out.items() if k not in ("curve", "marks", "text", "prompts")}, indent=1, default=float))
