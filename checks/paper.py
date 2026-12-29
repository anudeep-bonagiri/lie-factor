"""Is every number in the paper true to the results?  Exits 0 only when all of these hold:
1. paper/numbers.tex is what the results files give today.
2. No number is typed by hand in the text unless it is on the short list below, with a reason.
3. Every number in the finished PDF is a result, on that list, or drawn by a figure from the results.
4. The main claims come out the same when worked out here from the raw counts.
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "paper"))
import commits, fill

ALLOWED = {
    "90": "the bar being tested", "95": "the higher bar, and the usual 95% range", "0.9": "quoted from the team's post", "0.90": "the bar being tested", "0.95": "quoted from the team's post",
    "0": "lowest value of a scale", "1": "highest value of a scale", "2": "score for a confirmed verdict", "0.5": "a coin flip", "0.65": "the frozen pass mark", "0.7": "edge of fair, cited", "0.8": "top of fair, cited",
    "100": "the frozen least number of cases, and the advice", "10,000": "number of resamples, stats.DRAWS", "1,000": "per thousand", "5": "row of the width estimate", "25": "row of the width estimate",
    "92": "cases in the team's own check, cited", "22": "cited, Kaddour et al.", "77": "cited, Kaddour et al.", "330214": "issue number", "133843": "issue number", "0.555": "the first look, whose script was not kept",
    "24": "date, and millions of records, cited", "26": "date", "17": "date", "7": "date", "85": "a lower bar", "6.1": "name of a model, cited", "5.5": "name of a model, cited", "607": "the team's own count of dropped proposals, cited", "2026": "date", "84": "start of an axis", "4": "step 4 of the list", "3": "third of four points",
    "15": "number of bins, calibration.BINS", "0.05": "the one-sided 95% limit", "97.5": "the upper end of a 95% range", "8": "8 times in 10, calibration.checks", "10": "8 times in 10", "30": "fewest cases for a solid mark, in figures.py", "99": "a bar, and a share to earn",
    "80": "the share a team might need, an example", "50": "half of the readers' sheet, agreement.EACH", "20": "issues per reader", "18": "the readers' least age", "29": "date", "40": "minutes the readers were told to expect", "16": "most minutes a reader reported", "35": "minutes on the GPU, docs/PROOF.md", "21.9": "GB on the GPU, docs/PROOF.md", "2.0": "Apache 2.0, a licence"}
bad = []
say = lambda ok, what: (print(("ok   " if ok else "FAIL ") + what), None if ok else bad.append(what))
numbers, src = fill.numbers(), (ROOT / "paper" / "main.tex").read_text().replace(r"\input{checklist.tex}", (ROOT / "paper" / "checklist.tex").read_text())

want = "".join(rf"\expandafter\def\csname num@{k}\endcsname{{{fill.tex(v)}}}" + "\n" for k, v in sorted(numbers.items()))
say((ROOT / "paper" / "numbers.tex").read_text().split("\n", 1)[1] == want, "numbers.tex matches the results")

front, rest = src.split(r"\begin{document}")[1].split(r"\begin{thebibliography}")
body = front + rest.split(r"\end{thebibliography}")[1]  # the appendix and the checklist count too, the list of sources does not
used = set(re.findall(r"\\n\{([^}]+)\}", body))
say(used <= set(numbers), f"{len(used)} result numbers used, all known")
plain = re.sub(r"\\n\{[^}]*\}", " ", body)
plain = re.sub(r"(?s:\\begin\{equation\}.*?\\end\{equation\})|\\begin\{tabular\}\{.*\}|\\(?:multicolumn|cmidrule)(?:\([lr]+\))?\{[^}]*\}|\$1-\\mathrm\{BS\}[^$]*\$", " ", plain)  # equations and table columns
plain = re.sub(r"\\(?:begin|end|label|ref|cite|includegraphics|vspace|fontsize|setlength|url|parbox|fcolorbox|texttt|selectfont|enspace)(?:\[[^\]]*\])*(?:\{[^{}]*\})*", " ", plain)
plain = re.sub(r"(?<!\\)%.*|\\[a-z]+=\d+", " ", plain)  # comments and layout settings
plain = re.sub(r"\d+(\.\d+)?(pt|in|em|ex|\\textwidth)", " ", plain)
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w])")
typed = [x.rstrip(",") for x in NUM.findall(plain)]
odd = sorted({x for x in typed if x not in ALLOWED})
say(not odd, f"{len(typed)} numbers typed by hand, all on the list" + (f": {odd}" if odd else ""))

pdf = subprocess.run(["pdftotext", "-layout", str(ROOT / "gallery" / "sure-of-itself.pdf"), "-"], capture_output=True, text=True, check=True).stdout
text, sources = re.split(r"\n\s*References\s*\n", pdf)
text += re.split(r"\n\f?\s*A\s+More on what is already known\s*\n", sources)[1]  # the appendix and the checklist are checked as well
known = {x for v in numbers.values() for x in NUM.findall(v.replace("%", " "))} | set(ALLOWED)
figures = {x.rstrip("%") for m in json.loads((ROOT / "results" / "first.json").read_text())["months"].values() for x in (f"{m['share']:.0%}", f"{m['proposals']:,}")}
figures |= {str(b["n"]) for k in ("before", "after", "second") for b in json.loads((ROOT / "results" / "calibration.json").read_text())["diagram"][k]}  # cases under each reliability diagram
ticks = {str(x) for x in range(40, 101)} | {f"0.{x}" for x in range(1, 10)}
layout = {str(x) for x in range(1, 20)}  # pages, sections, citations, lists
section = part = 0; body = front  # sections of the appendix have letters
for kind in re.findall(r"\\((?:sub)?section)\{", body):
    section, part = (section + 1, 0) if kind == "section" else (section, part + 1)
    layout.add(f"{section}.{part}")
found = [x.rstrip(",") for x in NUM.findall(re.sub(r"[\u2212+±]", " ", re.sub(r"\[[\d, ]+\]", " ", text)).replace("%", " "))]
odd = sorted({x for x in found if x not in known | figures | ticks | layout})
say(not odd, f"{len(found)} numbers read from the PDF, all accounted for" + (f": {odd}" if odd else ""))
flat = re.sub(r"\s+", " ", text)
missing = sorted(k for k in used if k != "commit" and numbers[k] not in flat and not all(x in flat for x in numbers[k].split()))
say(not missing, "every result used in the text is in the PDF, so the PDF is current" + (f": {missing}" if missing else ""))

say(json.loads((ROOT / "paper" / "commits.json").read_text()) == commits.find(), "the commits quoted in the paper are the ones in this history")

one, two = (json.loads((ROOT / "results" / f"{k}.json").read_text()) for k in ("first", "second"))
b, m = one["bar"], one["rules"]["main"]
claims = {
    "83%": round(100 * b["at_or_above"]["accepted"] / b["at_or_above"]["n"]) == 83, "77%": round(100 * b["below"]["accepted"] / b["below"]["n"]) == 77,
    "both sides add up to all cases": b["at_or_above"]["n"] + b["below"]["n"] == m["cases"], "gap is 5.5 points": round(100 * (b["at_or_above"]["accepted"] / b["at_or_above"]["n"] - b["below"]["accepted"] / b["below"]["n"]), 1) == 5.5,
    "the three kinds of rejection add up": sum(one["rejected_as"].values()) == m["rejected"], "second set fails the frozen rule": two["rules"]["main"]["agent"] > .65 and two["rules"]["main"]["cases"] >= 100,
    "first set passes the kill test": all(one["rules"][k]["agent"] <= .65 for k in one["rules"]) and one["checks"]["no agent comment"]["agent"] <= .65,
    "lead holds only under main": [one["rules"][k]["both"]["lead_range"][0] > 0 for k in ("strict", "main", "loose")] == [False, True, False],
    "all second-set cases at 95% or more were accepted": two["bar"]["top"]["accepted"] == two["bar"]["top"]["n"]}
read = json.loads((ROOT / "results" / "agreement.json").read_text()); t = read["table"]; seen = read["same"] / read["compared"]
yes, went = (t["both_accepted"] + t["only_rules"]) / read["compared"], (t["both_accepted"] + t["only_person"]) / read["compared"]; chance = yes * went + (1 - yes) * (1 - went)
claims |= {"readers: the four cells add up and kappa comes out the same from them": sum(t.values()) == read["compared"] == 100 - read["unsure"] and t["both_accepted"] + t["neither"] == read["same"] and abs((seen - chance) / (1 - chance) - read["kappa"]) < 1e-9}
cal = json.loads((ROOT / "results" / "calibration.json").read_text())
S, bars, year = cal["sets"], {k: {round(b["bar"], 2): b for b in v} for k, v in cal["bars"].items()}, cal["months"]
claims |= {
    "calibration: skill is below 0 on VS Code, with either range": max(S["first"]["skill_range"][1], S["first"]["skill_range_people"][1]) < 0,
    "calibration: with plain clicks out the error is above chance and the skill range includes 0": S["clear"]["ece"] > S["clear"]["ece_if_perfect"][1] and S["clear"]["skill_range"][0] < 0 < S["clear"]["skill_range"][1],
    "calibration: on the smaller projects an exact number could show the same error": S["second"]["ece"] < S["second"]["ece_if_perfect"][1],
    "calibration: resampling people, all and after stay above chance, before does not": [S[k]["ece_range_people"][0] > S[k]["ece_if_perfect"][1] for k in ("first", "after", "before")] == [True, True, False],
    "calibration: groups of issues and single cases give the main score the same range": [round(x, 3) for x in S["first"]["agent_range"]] == [round(x, 3) for x in one["rules"]["main"]["agent_range"]],
    "bars: none up to 98% bought 90% on VS Code, 99% did": all(b["rate"] < .9 for t, b in bars["first"].items() if t < .985) and bars["first"][.99]["rate"] >= .9,
    "bars: 90% is earned on the smaller projects and ruled out on VS Code": bars["second"][.9]["low"] >= .9 and bars["first"][.9]["high"] < .9,
    "months: a bar for 80% was earned by the end of October and lost on November alone": year["2026-11"]["so_far"]["low"] >= .8 > year["2026-12"]["last"]["low"],
    "forecast: the past share beats the stated number, but not when people are resampled": cal["forward"]["stated_minus_rate_range"][0] > 0 > cal["forward"]["stated_minus_rate_people"][0]}
late, history = (json.loads((ROOT / "results" / f"{k}.json").read_text()) for k in ("after", "prompt_history"))
versions, months = late["prompts"]["all"], [v["share"] for m, v in two["months"].items() if m >= "2026-08"]
claims |= {
    "prompts: every readable version has the same rule for 90%, and only one used since then is missing": history["wordings_of_the_confidence_rule"] == 1 and history["all_have_the_rule"] and history["versions_used_since"] - history["of_those_published"] == 1,
    "prompts: the lowest came in the last week of August and the highest three weeks later": late["prompts"]["low"]["last"] == "2026-08-31" and late["prompts"]["high"]["first"] == "2026-09-19",
    "prompts: the versions add up to all proposals": sum(v["proposals"] for v in versions) == one["flow"]["proposals"],
    "second set: no climb": min(months) > .9 and len(months) == 5,
    "conclusions: almost every proposal to close was above the bar in December, but not almost every answer": one["months"]["2026-12"]["share"] > .9 > late["december_every_answer"]["share"]}
for name, ok in claims.items(): say(ok, name)
sys.exit(bool(bad))
