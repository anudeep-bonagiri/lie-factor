"""Turns results/*.json into LaTeX macros, so no result is ever typed by hand.  \\n{agent} prints 0.570.

numbers() is also what checks/paper.py compares the finished PDF with, and what the page and the slides are filled from.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MINUS = "\u2212"


def numbers():
    one, two, late = (json.loads((ROOT / "results" / f"{k}.json").read_text()) for k in ("first", "second", "after"))
    rec = {k: json.loads((ROOT / "results" / f"{k}.recount.json").read_text()) for k in ("first", "second")}
    n = {}
    i = lambda v: f"{int(v):,}"
    s = lambda v: f"{v:.3f}".replace("-", MINUS)
    sign = lambda v: ("+" if v >= 0 else MINUS) + f"{abs(v):.3f}"
    p = lambda v: f"{100 * v:.0f}%"
    pts = lambda v: f"{100 * v:.1f}".replace("-", MINUS)
    rng = lambda r, f=s: f"{f(r[0])} to {f(r[1])}"

    for tag, d in (("", one), ("two.", two)):
        f, m = d["flow"], d["rules"]["main"]
        for k in ("reviewed", "proposals", "human", "auto_closed", "undecided", "no_reason", "withdrawn_now", "wrong_then_rereviewed", "removed_open"):
            n[tag + k] = i(f[k])
        n[tag + "other_closes"] = i(f["other_bot"] + f["reporter"] + f["gone"])
        n[tag + "cases"], n[tag + "accepted"], n[tag + "rejected"], n[tag + "people"] = i(m["cases"]), i(m["accepted"]), i(m["rejected"]), i(m["people"])
        n[tag + "agent"], n[tag + "agent.range"], n[tag + "agent.people"] = s(m["agent"]), rng(m["agent_range"]), rng(m["agent_range_people"])
        b = m["both"]
        n.update({tag + "both": i(b["cases"]), tag + "both.rejected": i(b["cases"] - b["accepted"]), tag + "both.agent": s(b["agent"]), tag + "both.second": s(b["second"]), tag + "lead": sign(b["lead"]),
                  tag + "lead.plain": s(abs(b["lead"])), tag + "lead.range": rng(b["lead_range"], sign), tag + "lead.people": rng(b["lead_range_people"], sign),
                  tag + "second.range": rng(b["second_range"])})
        for k, t in (("below", "below"), ("at_or_above", "above"), ("top", "top")):
            v = d["bar"][k]; n[f"{tag}{t}"], n[f"{tag}{t}.n"], n[f"{tag}{t}.k"], n[f"{tag}{t}.not"] = p(v["share"]), i(v["n"]), i(v["accepted"]), i(v["n"] - v["accepted"])
        n[tag + "stated"], n[tag + "stated.above"], n[tag + "overall"] = p(d["stated"]["mean"]), p(d["stated"]["mean_at_or_above"]), p(d["stated"]["accepted"])
        n[tag + "over"], n[tag + "over.range"] = pts(d["stated"]["over"]), rng(d["stated"]["over_range"], pts)
        for v, x in d["verdicts"].items(): n[f"{tag}{v}"], n[f"{tag}{v}.n"] = p(x["share"]), i(x["n"])
        for w, x in d["within"].items(): n[f"{tag}within.{w.split()[-1]}"] = s(x["score"])
        r = rec["first" if tag == "" else "second"]
        n[tag + "checked"], n[tag + "index"] = i(r["checked"]), i(r["proposals_in_index"])
    n["gap"], n["gap.range"], n["gap.people"] = pts(one["bar"]["gap"]), rng(one["bar"]["gap_range"], pts), rng(one["bar"]["gap_range_people"], pts)
    for rule in ("strict", "loose"):
        x = one["rules"][rule]
        n.update({f"{rule}.cases": i(x["cases"]), f"{rule}.accepted": i(x["accepted"]), f"{rule}.rejected": i(x["rejected"]), f"{rule}.share": p(x["accepted"] / x["cases"]), f"{rule}.agent": s(x["agent"]), f"{rule}.agent.range": rng(x["agent_range"]),
                  f"{rule}.lead": sign(x["both"]["lead"]), f"{rule}.lead.range": rng(x["both"]["lead_range"], sign)})
    for name, k in (("nocomment", "no agent comment"), ("noplain", "no plain click"),
                    ("before", "before automatic closing"), ("after", "after automatic closing")):
        x = one["checks"][k]
        n.update({f"{name}.cases": i(x["cases"]), f"{name}.accepted": i(x["accepted"]), f"{name}.both": i(x["both"]["cases"]), f"{name}.rejected": i(x["rejected"]), f"{name}.agent": s(x["agent"]), f"{name}.agent.range": rng(x["agent_range"]), f"{name}.second": s(x["both"]["second"]),
                  f"{name}.lead": sign(x["both"]["lead"]), f"{name}.lead.range": rng(x["both"]["lead_range"], sign), f"{name}.share": p(x["accepted"] / x["cases"])})
    kinds = [one["kinds"][k]["agent"] for k in one["kinds"]]
    n["kinds.low"], n["kinds.high"] = s(min(kinds)), s(max(kinds))
    n["plain"], n["otherreason"], n["removed"] = (i(one["rejected_as"][k]) for k in ("plain_click", "other_reason", "removed_or_wrong"))
    for k, t in (("no bar", "none"), ("0.90 bar", "ninety"), ("0.95 bar", "ninetyfive"), ("confirmed", "conf"), ("confirmed and 0.95", "confninetyfive")):
        v = one["act_alone"][k]; n[f"alone.{t}.n"], n[f"alone.{t}"], n[f"alone.{t}.not"] = i(v["n"]), p(v["share"]), i(v["n"] - v["accepted"])
    d = late["plain_click"]  # the corrected count: closes by a merged fix are not idle clicks
    n["plain.idle"], n["plain.fix"], n["clear.conf"] = i(d["count"]), i(d["closed_by_a_fix"]), p(d["confirmed"]["share"])
    for name, g in (("clear", d["without"]), ("again", late["bot_reclosed"]), ("again2", late["bot_reclosed_second"]), ("intime", late["verdict_before"])):
        b = g["bar"]
        n.update({f"{name}.cases": i(g["cases"]), f"{name}.share": p(g["accepted"] / g["cases"]), f"{name}.agent": s(g["agent"]), f"{name}.agent.range": rng(g["agent_range"]), f"{name}.lead": sign(g["both"]["lead"]), f"{name}.lead.range": rng(g["both"]["lead_range"], sign),
                  f"{name}.below": p(b["below"]["share"]), f"{name}.above": p(b["at_or_above"]["share"]), f"{name}.top": p(b["top"]["share"])})
    n["again.added"], n["again2.added"], n["intime.rejected"] = i(late["bot_reclosed"]["added"]), i(late["bot_reclosed_second"]["added"]), i(late["verdict_before"]["both"]["rejected"])
    for k in ("before", "after"):
        b = late["periods"][k]; n[f"{k}.below"], n[f"{k}.above"], n[f"{k}.below.n"] = p(b["below"]["share"]), p(b["at_or_above"]["share"]), i(b["below"]["n"])
    d = late["second_minus_before"]; n["jump.before"], n["jump.before.range"] = sign(d["difference"]), rng(d["range"], sign)
    d = late["second_people"]; n["two.persons"], n["two.persons.both"], n["two.repositories"] = i(d["count"]), i(d["also_in_first"]), ["none", "one", "two", "three", "four", "five", "six", "seven", "eight"][d["repositories"]]
    h = json.loads((ROOT / "results" / "verdict_history.json").read_text()); n["rechecked"], n["rechecked.had"] = i(h["checked_again_after_the_close"]), i(h["had_a_verdict_before"])
    for k, v in json.loads((ROOT / "paper" / "commits.json").read_text()).items(): n["commit." + k] = v
    months = one["months"]
    for k, t in (("2026-07", "jul"), ("2026-10", "oct"), ("2026-12", "dec")): n[t], n[t + ".n"] = p(months[k]["share"]), i(months[k]["proposals"])
    d = late["second_minus_first"]; n["jump"], n["jump.range"] = sign(d["difference"]), rng(d["range"], sign)
    d = late["after_minus_before"]; n["drop"], n["drop.range"] = sign(d["difference"]), rng(d["range"], sign)
    n["shuffle"] = f"{late['second_shuffle']['as_high'] * 1000:.1f} in 1,000"
    d = late["agent_among_confirmed"]; n["amongconf"], n["amongconf.range"] = s(d["agent"]), rng(d["range"])
    n["bot.confirmed"] = i(late["bot_closes_as_accepted"]["still_confirmed"])
    n["withbot"] = s(late["bot_closes_as_accepted"]["agent"])
    n["leaveout.low"], n["leaveout.high"] = s(late["leave_one_person_out"]["low"]), s(late["leave_one_person_out"]["high"])
    n["topfive"] = p(late["people"]["top_five_share"])
    for k in ("5", "25", "100"): n["width." + k] = f"{late['half_width'][k]:.2f}"
    t = late["text"]  # the text test of docs/AFTER_PLAN.md
    short = {"vectors": "main", "words": "words", "asked": "asked", "reason": "reason"}
    for tag, g in (("text.", t["test"]), ("text2.", t["second"]), ("textkind.", t["checks"]["same kind of reason"]), ("textplain.", t["checks"]["plain clicks out"]),
                   ("textstrict.", t["checks"]["strict"]), ("textmonth.", t["checks"]["month by month"]), ("textearly.", t["checks"]["before automatic closing"]), ("textlate.", t["checks"]["after automatic closing"])):
        n[tag + "cases"], n[tag + "rejected"], n[tag + "agent"], n[tag + "agent.range"] = i(g["cases"]), i(g["rejected"]), s(g["agent"]), rng(g["agent_range"])
        for k, m in g["models"].items():
            k = tag + short[k]
            n[k], n[k + ".range"], n[k + ".lead"], n[k + ".lead.range"] = s(m["score"]), rng(m["range"]), sign(m["lead"]), rng(m["lead_range"], sign)
            if "lead_range_people" in m: n[k + ".lead.people"] = rng(m["lead_range_people"], sign)
    n["text.learn"], n["text.learn.rejected"], n["text.left_out"] = i(t["learn"]["cases"]), i(t["learn"]["rejected"]), i(t["left_out"])
    n["text.penalty.low"], n["text.penalty.high"] = s(min(t["any_penalty"])), s(max(t["any_penalty"]))
    said = [g["mean"] for g in t["calibration"]["model"]]
    n["text.said"], n["text.accepted"], n["text.said.low"], n["text.said.high"] = p(sum(said) / len(said)), p(t["test"]["accepted"] / t["test"]["cases"]), p(min(said)), p(max(said))
    n["text.same"], n["text.same.main"], n["text.same.agent"] = i(t["same_number"]["kept"]), p(t["same_number"]["model"]["share"]), p(t["same_number"]["agent"]["share"])
    n["text.mass"], n["text.memory"] = p(t["asked"]["mean_mass"]), f"{t['asked']['most_memory_gb']:.1f}"
    n["text2.low"], n["text2.high"] = s(min(m["score"] for m in t["second"]["models"].values())), s(max(m["score"] for m in t["second"]["models"].values()))
    d = late["prompts"]  # the versions of the prompt, and the bar at other heights
    n["prompts"], n["prompts.big"] = i(d["versions"]), i(d["at_least_30"])
    for k in ("low", "high"):
        n[f"prompt.{k}"], n[f"prompt.{k}.n"] = p(d[k]["share"]), i(d[k]["proposals"])
        for kind, v in d[k]["kinds"].items(): n[f"prompt.{k}.{kind}"], n[f"prompt.{k}.{kind}.n"] = p(v["share"]), i(v["proposals"])
    for k in ("newest", "older"):
        v = d["after_bot"][k]; n[f"prompt.{k}"], n[f"prompt.{k}.range"], n[f"prompt.{k}.cases"], n[f"prompt.{k}.rejected"] = s(v["agent"]), rng(v["range"]), i(v["cases"]), i(v["rejected"])
    n["prompt.lead"], n["prompt.lead.range"] = sign(d["after_bot_difference"]["difference"]), rng(d["after_bot_difference"]["range"], sign)
    h = json.loads((ROOT / "results" / "prompt_history.json").read_text())
    n["prompt.used"], n["prompt.public"], n["prompt.wordings"], n["prompt.proposals"] = i(h["versions_used_since"]), i(h["of_those_published"]), i(h["wordings_of_the_confidence_rule"]), i(h["proposals_under_them"])
    for g in late["gap_by_bar"]:
        k = f"gap{100 * g['bar']:.0f}"; n[k], n[k + ".people"], n[k + ".below"], n[k + ".share"] = pts(g["gap"]), rng(g["range_people"], pts), i(g["below"]), p(g["share_at_or_above"])
    n["engine.copilot"], n["engine.codex"] = i(late["engines"]["copilot"]), i(late["engines"]["codex"])
    n["dec.every"], n["dec.every.n"] = p(late["december_every_answer"]["share"]), i(late["december_every_answer"]["answers"])
    shares = [v["share"] for m, v in two["months"].items() if m >= "2026-08"]; n["two.month.low"], n["two.month.high"] = p(min(shares)), p(max(shares))
    n["commit"] = one["commit"][:12]
    return n


def tex(v):
    return v.replace("%", r"\%")


if __name__ == "__main__":
    out = "".join(rf"\expandafter\def\csname num@{k}\endcsname{{{tex(v)}}}" + "\n" for k, v in sorted(numbers().items()))
    (ROOT / "paper" / "numbers.tex").write_text("% Written by paper/fill.py from results/. Do not edit.\n" + out)
    (ROOT / "gallery" / "numbers.json").write_text(json.dumps(numbers(), indent=1, ensure_ascii=False) + "\n")
    print(len(numbers()), "numbers")
