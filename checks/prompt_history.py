"""Did the prompt's own rule for the confidence change?  python checks/prompt_history.py   (under a minute)

The team publishes the text of its review prompt, with the same hash that every record in the ledger carries. This opens every published
version and compares the paragraph that says what the number means. Counts only, written to results/prompt_history.json.
"""
import hashlib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
import ledger, rules

STORE, MAIN, FILE = ROOT / ".raw" / "prompts", "5f811c2b0feb12f8e17e06336371723841ec67a8", "policy/microsoft/vscode/review-item.md"
git = lambda *a, data=None: subprocess.run(["git", *a], cwd=STORE, input=data, capture_output=True, check=True).stdout
if not (STORE / ".git").exists():
    STORE.mkdir(parents=True, exist_ok=True)
    git("init", "-q"); git("remote", "add", "origin", ledger.URL)
    git("config", "remote.origin.promisor", "true"); git("config", "remote.origin.partialclonefilter", "blob:none")
git("fetch", "-q", "--filter=blob:none", "origin", MAIN)  # every folder in one request, no file contents
commits = [line.split() for line in git("log", "--format=%cs %H", MAIN).decode().splitlines()][::-1]
texts = {}  # each different file, with the day it first appeared
for day, c in commits:
    got = git("ls-tree", c, FILE).decode().split()
    if got: texts.setdefault(got[2], day)
git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin", data="\n".join(texts).encode() + b"\n")
published = {}
for blob, day in texts.items():
    text = git("cat-file", "blob", blob).decode()
    rule = re.search(r"^- `confidence` — .*?(?=\n\n)", text, re.S | re.M)
    published.setdefault(re.search(r"Policy hash `([0-9a-f]{16})`", text).group(1), (day, hashlib.sha256(rule.group(0).encode()).hexdigest() if rule else None))

props = [r for r in ledger.load("microsoft/vscode") if rules.proposal(r)]
begins = {}
for r in props:
    begins[r["policyHash"]] = min(begins.get(r["policyHash"], "9"), r["reviewedAt"][:10])
first_day = min(day for day, _ in published.values())
seen = [h for h in begins if h in published]
since = [h for h in begins if begins[h] >= min(begins[h] for h in seen)]
out = dict(versions_with_proposals=len(begins), first_published=first_day, versions_used_since=len(since), of_those_published=len(seen),
           wordings_of_the_confidence_rule=len({published[h][1] for h in seen}), all_have_the_rule=all(published[h][1] for h in seen),
           proposals_under_them=sum(r["policyHash"] in published for r in props), proposals=len(props))
(ROOT / "results" / "prompt_history.json").write_text(json.dumps(out, indent=1) + "\n")
print(out)
