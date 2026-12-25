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
    "24": "date", "7": "date", "607": "the team's own count of dropped proposals, cited", "2026": "date", "84": "start of an axis", "4": "step 4 of the list"}
bad = []
say = lambda ok, what: (print(("ok   " if ok else "FAIL ") + what), None if ok else bad.append(what))
numbers, src = fill.numbers(), (ROOT / "paper" / "main.tex").read_text()

want = "".join(rf"\expandafter\def\csname num@{k}\endcsname{{{fill.tex(v)}}}" + "\n" for k, v in sorted(numbers.items()))
say((ROOT / "paper" / "numbers.tex").read_text().split("\n", 1)[1] == want, "numbers.tex matches the results")

body = src.split(r"\begin{document}")[1].split(r"\begin{thebibliography}")[0]
used = set(re.findall(r"\\n\{([^}]+)\}", body))
say(used <= set(numbers), f"{len(used)} result numbers used, all known")
plain = re.sub(r"\\n\{[^}]*\}", " ", body)
plain = re.sub(r"\\(?:begin|end|label|ref|cite|includegraphics|vspace|fontsize|setlength|url|parbox|fcolorbox|texttt|selectfont|enspace)(?:\[[^\]]*\])*(?:\{[^{}]*\})*", " ", plain)
plain = re.sub(r"(?<!\\)%.*|\\[a-z]+=\d+", " ", plain)  # comments and layout settings
plain = re.sub(r"\d+(\.\d+)?(pt|in|em|ex)\b", " ", plain)
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w])")
typed = [x.rstrip(",") for x in NUM.findall(plain)]
odd = sorted({x for x in typed if x not in ALLOWED})
say(not odd, f"{len(typed)} numbers typed by hand, all on the list" + (f": {odd}" if odd else ""))

pdf = subprocess.run(["pdftotext", "-layout", str(ROOT / "gallery" / "sure-of-itself.pdf"), "-"], capture_output=True, text=True, check=True).stdout
text = re.split(r"\n\s*References\s*\n", pdf)[0]
known = {x for v in numbers.values() for x in NUM.findall(v.replace("%", " "))} | set(ALLOWED)
figures = {x.rstrip("%") for m in json.loads((ROOT / "results" / "first.json").read_text())["months"].values() for x in (f"{m['share']:.0%}", f"{m['proposals']:,}")}
ticks = {str(x) for x in range(50, 101)} | {f"0.{x}" for x in range(1, 10)}
layout = {str(x) for x in range(1, 20)}  # pages, sections, citations, lists
section = part = 0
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
for name, ok in claims.items(): say(ok, name)
sys.exit(bool(bad))
