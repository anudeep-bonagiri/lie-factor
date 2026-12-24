"""Every number in the paper, from the pinned commit: python analysis/run.py first|second  ->  results/<set>.json"""
import json, sys
import numpy as np
import ledger, rules
from stats import auc, resample, wilson, within

BANDS = [(0, .80), (.80, .85), (.85, .90), (.90, .93), (.93, .95), (.95, .97), (.97, 1.01)]
VERDICTS = {"refuted": 0, "unverifiable": 1, "confirmed": 2}


def share(ok):
    k, n = int(np.sum(ok)), len(ok)
    return dict(n=n, accepted=k, share=k / n if n else None, range=wilson(k, n) if n else None)


def score(rows, rule="main", people=False):
    """Q1 and Q2 on one group of cases under one definition of accepted."""
    rows = [r for r in rows if rules.accepted(r, rule) is not None]
    ok = np.array([rules.accepted(r, rule) for r in rows], bool)
    conf = np.array([r["confidence"] for r in rows])
    who = np.array([r["person"] if r["person"] is not None else -1 for r in rows])
    out = dict(cases=len(ok), accepted=int(ok.sum()), rejected=int((~ok).sum()))
    if 0 < ok.sum() < len(ok):
        out["agent"], out["agent_range"] = auc(conf, ok), resample(lambda i: auc(conf[i], ok[i]), len(ok))
        if people:
            out["people"] = len(set(who))
            out["agent_range_people"] = resample(lambda i: auc(conf[i], ok[i]), len(ok), who)
    has = np.array([rules.second_score(r) is not None for r in rows], bool)
    if has.any() and 0 < ok[has].sum() < has.sum():
        s = np.array([rules.second_score(r) for r in rows if rules.second_score(r) is not None], float)
        c, o, w = conf[has], ok[has], who[has]
        both = dict(cases=len(o), accepted=int(o.sum()), agent=auc(c, o), second=auc(s, o), lead=auc(s, o) - auc(c, o))
        f = lambda i: (auc(c[i], o[i]), auc(s[i], o[i]), auc(s[i], o[i]) - auc(c[i], o[i]))
        r = resample(f, len(o))
        both.update(agent_range=r[0:2], second_range=r[2:4], lead_range=r[4:6])
        if people:
            both["lead_range_people"] = resample(f, len(o), w)[4:6]
        out["both"] = both
    return out


def flow(rows):
    """Where every close proposal went."""
    p = [r for r in rows if rules.proposal(r)]
    human = [r for r in p if rules.human_decided(r)]
    rest = [r for r in p if not rules.human_decided(r)]
    closed = [r for r in rest if r.get("currentState") == "closed"]
    auto = [r for r in closed if "autoClosedAt" in r]
    other = [r for r in closed if "autoClosedAt" not in r]
    role = lambda x: sum(r.get("closerRole") == x for r in other)
    return dict(reviewed=len(rows), proposals=len(p), human=len(human), no_reason=sum(rules.reason(r) is None for r in human),
                removed_open=sum(r.get("currentState") != "closed" for r in human), auto_closed=len(auto),
                auto_replied=sum("autoObjectedAt" in r for r in auto), other_bot=role("bot"), reporter=role("reporter"),
                gone=role("gone"), undecided=len(rest) - len(closed),
                withdrawn_now=sum(r.get("previousTriageAction") == "propose-close" for r in rows if not rules.proposal(r)),
                wrong_then_rereviewed=sum(r.get("priorCloseVerdict") == "wrong" for r in rows if not rules.proposal(r)),
                first_decision=min((r["closedAt"] for r in human if "closedAt" in r), default=None),
                last_decision=max((r["closedAt"] for r in human if "closedAt" in r), default=None))


def plain_click(r):
    return (r.get("stateReason") == "completed" and not rules.used_comment(r) and rules.reason(r) != "fixed" and not rules.reversed_(r))


def run(repos):
    by_repo = {repo: ledger.load(repo) for repo in repos}
    people = {}
    for repo, rows in by_repo.items():  # a person number is only unique inside one repository
        for r in rows:
            r["person"] = None if r["person"] is None else people.setdefault((repo, r["person"]), len(people))
    rows = [r for x in by_repo.values() for r in x]
    main = [r for r in rows if rules.accepted(r, "main") is not None]
    ok = np.array([rules.accepted(r, "main") for r in main], bool)
    conf = np.array([r["confidence"] for r in main])
    who = np.array([r["person"] if r["person"] is not None else -1 for r in main])
    out = dict(commit=ledger.COMMIT, repositories=repos, flow=flow(rows))
    out["rules"] = {rule: score(rows, rule, people=True) for rule in ("strict", "main", "loose")}
    if not len(main):
        return out

    hi, every = conf >= .9, np.arange(len(ok))
    out["bar"] = dict(below=share(ok[~hi]), at_or_above=share(ok[hi]), middle=share(ok[hi & (conf < .95)]), top=share(ok[conf >= .95]))
    if hi.any() and (~hi).any():
        gap = lambda i: ok[i][hi[i]].mean() - ok[i][~hi[i]].mean() if 0 < hi[i].sum() < len(i) else np.nan
        out["bar"].update(gap=float(gap(every)), gap_range=resample(gap, len(ok)), gap_range_people=resample(gap, len(ok), who))
    over = lambda i: conf[i].mean() - ok[i].mean()
    out["stated"] = dict(mean=float(conf.mean()), accepted=float(ok.mean()), over=float(over(every)), over_range=resample(over, len(ok)),
                         over_range_people=resample(over, len(ok), who), mean_at_or_above=float(conf[hi].mean()) if hi.any() else None)
    out["bands"] = [dict(low=a, high=b, mean=float(conf[m].mean()), **share(ok[m])) for a, b in BANDS if (m := (conf >= a) & (conf < b)).any()]
    out["verdicts"] = {v: share(np.array([o for r, o in zip(main, ok) if r.get("verifyVerdict") == v])) for v in VERDICTS}
    conf2 = np.array([r.get("verifyVerdict") == "confirmed" for r in main])
    out["act_alone"] = {name: share(ok[m]) for name, m in {
        "no bar": conf >= 0, "0.90 bar": hi, "0.95 bar": conf >= .95, "confirmed": conf2, "confirmed and 0.95": conf2 & (conf >= .95)}.items()}
    out["kinds"] = {k: score([r for r in main if rules.reason(r) == k]) for k in ("fixed", "duplicate", "judgement")}
    out["rejected_as"] = dict(removed_or_wrong=sum(rules.reversed_(r) for r, o in zip(main, ok) if not o),
                              plain_click=sum(plain_click(r) for r, o in zip(main, ok) if not o))
    out["rejected_as"]["other_reason"] = int((~ok).sum()) - sum(out["rejected_as"].values())

    starts = [r["autoClosedAt"] for r in rows if rules.proposal(r) and "autoClosedAt" in r]
    late = [r for r in main if "verifiedAt" in r and "closedAt" in r and r["verifiedAt"] > r["closedAt"]]
    out["checks"] = {"no agent comment": score([r for r in main if not rules.used_comment(r)]),
                     "no plain click": score([r for r in main if not plain_click(r)]),
                     "verdict came after the close": score(late)}
    if starts:
        out["first_auto_close"] = min(starts)
        out["checks"]["before automatic closing"] = score([r for r in main if r.get("closedAt", r.get("dismissedAt")) < min(starts)])
        out["checks"]["after automatic closing"] = score([r for r in main if r.get("closedAt", r.get("dismissedAt")) >= min(starts)])
    out["within"] = {name: within(conf, ok, key) for name, key in {
        "review month": [r["reviewedAt"][:7] for r in main], "kind": [rules.reason(r) for r in main],
        "person": list(who), "repository": [r["repo"] for r in main]}.items()}
    if len(repos) > 1:
        out["by_repository"] = {repo: score(x) for repo, x in by_repo.items()}
    props = [r for r in rows if rules.proposal(r)]
    months = sorted({r["reviewedAt"][:7] for r in props})
    out["months"] = {m: dict(proposals=len(c), at_or_above_90=int((c >= .9).sum()), share=float((c >= .9).mean()), median=float(np.median(c)))
                     for m in months for c in [np.array([r["confidence"] for r in props if r["reviewedAt"][:7] == m])]}
    return out


if __name__ == "__main__":
    which = sys.argv[1]
    result = run({"first": ledger.FIRST, "second": ledger.SECOND}[which])
    path = ledger.ROOT / "results" / f"{which}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result, indent=1) + "\n")
    print("wrote", path.relative_to(ledger.ROOT))
