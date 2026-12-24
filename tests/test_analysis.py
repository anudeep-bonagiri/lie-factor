import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import ledger, rules, run
from stats import auc, resample, wilson, within


def rec(**k):
    base = dict(triageAction="propose-close", closeReason="duplicate", currentState="closed", closerRole="team", stateReason="duplicate",
                confidence=.9, repo="x/y", number=1, person=0, reviewedAt="2026-10-01", closedAt="2026-10-02")
    return {k2: v for k2, v in {**base, **k}.items() if v is not None}


def test_auc_by_hand_and_by_every_pair():
    assert auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1
    assert auc([1, 1, 1], [0, 1, 1]) == .5
    rng = np.random.default_rng(1); s = rng.integers(0, 6, 80); g = rng.random(80) < .7
    pairs = [(a > b) + (a == b) / 2 for a in s[g] for b in s[~g]]
    assert abs(auc(s, g) - np.mean(pairs)) < 1e-12


def test_range_holds_the_estimate_for_each_output():
    rng = np.random.default_rng(2); x = rng.normal(5, 1, 300); y = rng.normal(-5, 1, 300)
    r = resample(lambda i: (x[i].mean(), y[i].mean()), 300, draws=500)
    assert r[0] < x.mean() < r[1] and r[2] < y.mean() < r[3]
    lo, hi = resample(lambda i: x[i].mean(), 300, groups=np.arange(300) // 30, draws=500)
    assert lo < x.mean() < hi


def test_wilson_against_a_published_example():
    lo, hi = wilson(8, 10)  # 0.4902 to 0.9433, the usual textbook case
    assert abs(lo - .4902) < 1e-3 and abs(hi - .9433) < 1e-3


def test_within_only_compares_inside_a_group():
    w = within([1, 2, 9, 10], [1, 0, 1, 0], ["a", "a", "b", "b"])
    assert w == dict(score=0, pairs=2)


def test_only_team_decisions_count():
    assert rules.human_decided(rec())
    for role in ("bot", "reporter", "gone"):
        assert not rules.human_decided(rec(closerRole=role))
    assert not rules.human_decided(rec(autoClosedAt="2026-11-01"))
    assert not rules.human_decided(rec(currentState=None, closerRole=None))
    assert not rules.human_decided(rec(triageAction="keep-open"))
    assert rules.human_decided(rec(currentState=None, closerRole=None, dismissedAt="2026-11-01"))


def test_three_rules():
    three = lambda r: [rules.accepted(r, x) for x in ("strict", "main", "loose")]
    assert three(rec(proposedCommentUsed="verbatim")) == [True, True, True]
    assert three(rec(proposedCommentUsed="none")) == [False, True, True]
    assert three(rec(stateReason="completed")) == [False, False, True]
    assert three(rec(stateReason="not_planned", closedLabels="bug, *duplicate")) == [False, True, True]
    assert three(rec(proposedCommentUsed="verbatim", closeVerdict="wrong")) == [False, False, False]
    assert three(rec(dismissedAt="2026-11-01", dismissedKind="disagree")) == [False, False, False]
    assert three(rec(dismissedAt="2026-11-01", dismissedKind="already-handled")) == [False, True, True]
    assert three(rec(closeReason=None, proposedCommentUsed="verbatim")) == [True, None, True]


def test_reasons():
    assert rules.reason(rec(closeReason=None, proposedLabel="*duplicate")) == "duplicate"
    assert rules.reason(rec(closeReason=None, fixedSha="abc")) == "fixed"
    assert rules.reason(rec(closeReason="as-designed")) == "judgement"
    assert rules.accepted(rec(closeReason="as-designed", stateReason="not_planned"), "main") is True
    assert rules.accepted(rec(closeReason="as-designed", stateReason="duplicate"), "main") is False
    assert rules.accepted(rec(closeReason="implemented-on-main", stateReason="completed"), "main") is True


def test_front_matter_with_dashes_inside_a_value():
    assert ledger.front_matter('---\na: "x --- y"\nb: 3\n---\nbody\n---\n') == {"a": "x --- y", "b": "3"}


def test_score_on_a_made_up_agent_that_knows():
    rows = [rec(number=i, confidence=.6 + i / 100, stateReason="duplicate" if i > 10 else "completed", person=i % 3,
                verifyVerdict="confirmed" if i % 2 else "refuted") for i in range(30)]
    s = run.score(rows, people=True)
    assert s["agent"] == 1 and s["cases"] == 30 and s["both"]["second"] < .7 and s["both"]["lead"] < 0
    assert s["both"]["lead_range"][0] <= s["both"]["lead"] <= s["both"]["lead_range"][1]


def test_your_log_reads_messy_files(tmp_path):
    import your_log
    f = tmp_path / "log.csv"
    f.write_text("\ufeffConfidence,Accepted,Date\n0.95,yes,2026-10-01\n0.80,0,2026-10-02\nnot a number,1,\n1.7,1,\n0.9,maybe,\n0.92,TRUE,\n")
    rows, skipped = your_log.read(f)
    assert rows == [(.95, True, "2026-10"), (.8, False, "2026-10"), (.92, True, "")] and skipped == 3
    text = "\n".join(your_log.report(rows))
    assert "3 decisions, 1 refused" in text and "Too few refused" in text
    (tmp_path / "bad.csv").write_text("a,b\n1,2\n"); assert your_log.read(tmp_path / "bad.csv") == ([], 1)
    (tmp_path / "empty.csv").write_text(""); assert your_log.read(tmp_path / "empty.csv") == ([], 0)
    assert len(your_log.report([(.9, True, "")] * 5)) == 3  # nobody ever refused: no score, no crash
