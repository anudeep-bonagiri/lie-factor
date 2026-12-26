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


def test_your_log_warns_when_either_side_is_small(tmp_path):
    import your_log
    few_yes = [(.99, True, "")] * 3 + [(.8, False, "")] * 150
    assert "Too few accepted" in "\n".join(your_log.report(few_yes)) and "You have 3" in "\n".join(your_log.report(few_yes))
    few_no = [(.99, True, "")] * 150 + [(.8, False, "")] * 3
    assert "Too few refused" in "\n".join(your_log.report(few_no)) and "Too few accepted" not in "\n".join(your_log.report(few_no))
    enough = [(.99, True, "")] * 100 + [(.8, False, "")] * 100
    assert "Too few" not in "\n".join(your_log.report(enough))


def test_your_log_does_not_guess_dates_or_bars(tmp_path):
    import subprocess, your_log
    f = tmp_path / "log.csv"
    f.write_text("confidence,accepted,date\n0.95,1,02/01/2026\n0.8,0,2026-10-02\n0.8,0,2026-13-02\n")
    assert [r[2] for r in your_log.read(f)[0]] == ["", "2026-10", ""]
    go = lambda bar: subprocess.run([sys.executable, your_log.__file__, str(f), "--bar", bar], capture_output=True, text=True)
    assert go("90").returncode and "write 0.9" in go("90").stderr and go("nan").returncode
    good = go("0.9")
    assert good.returncode == 0 and "2 dates" in good.stdout and "2026-10: " in good.stdout and "02/01" not in good.stdout


def test_text_test_reads_nothing_it_should_not():
    import text
    record = ('---\nnumber: 7\nconfidence: 0.93\ncloseReason: duplicate\nclosedBy: some-person\nreviewedAt: "2026-10-01"\n---\n\n# Issue #7 — It breaks\n\n## Summary\n\nSame as '
              'https://github.com/microsoft/vscode/issues/123456 says some-person and @other-one on 2026-09-30, me@mail.com, /Users/joe/x, abc1234def.\n\n## Proposed action\n\n'
              '- **Item type:** bug\n- **Confidence:** 0.93\n- **Proposed comment:**\n\n  > Thanks\n\n## Evidence\n\n- **x:** see #4567\n\n---\nReviewed by a tool')
    got = text.clean(record, text.account_names([record]))
    assert "It breaks" in got and "Item type" in got and "Thanks" in got and "duplicate" in got
    for gone in ("0.93", "onfidence", "some-person", "other-one", "2026", "mail.com", "joe", "123456", "4567", "abc1234def", "Reviewed by"):
        assert gone not in got, gone


def test_text_test_compares_on_the_same_cases():
    import text_models
    rng = np.random.default_rng(4); ok = rng.random(300) < .7; good = ok + rng.normal(0, 1, 300); noise = rng.normal(0, 1, 300)
    c = text_models.compare(dict(good=good, noise=noise), noise, ok)
    assert abs(c["models"]["good"]["lead"] - (auc(good, ok) - auc(noise, ok))) < 1e-12 and c["models"]["good"]["lead_range"][0] > 0
    assert c["models"]["noise"]["lead"] == 0 and c["rejected"] == int((~ok).sum())


def test_text_test_finds_nothing_in_noise():
    import text_models
    rng = np.random.default_rng(5); X = rng.normal(0, 1, (400, 20)); ok = rng.random(400) < .7; order = np.arange(400).astype(str)
    f, _ = text_models.fit("vectors", X, None, ok, np.arange(300), order)
    assert .3 < auc(f(np.arange(300, 400)), ok[300:]) < .7
