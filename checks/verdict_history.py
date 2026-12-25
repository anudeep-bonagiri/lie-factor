"""Had the second AI already spoken when a person closed the issue?  python checks/verdict_history.py   (downloads old index files, a few minutes at most)

The ledger keeps only the date of the latest check. For every decided case whose latest check came after the close, this opens the team's
index as it was published last before that close and looks for a verdict there. Counts only, written to results/verdict_history.json.
"""
import bisect, collections, json, subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
import ledger, rules

STORE, MAIN = ROOT / ".raw" / "history", "5f811c2b0feb12f8e17e06336371723841ec67a8"
git = lambda *a, data=None: subprocess.run(["git", *a], cwd=STORE, input=data, capture_output=True, check=True).stdout
if not (STORE / ".git").exists():
    STORE.mkdir(parents=True, exist_ok=True)
    git("init", "-q"); git("remote", "add", "origin", ledger.URL)
    git("config", "remote.origin.promisor", "true"); git("config", "remote.origin.partialclonefilter", "tree:0")
git("fetch", "-q", "--filter=tree:0", "origin", MAIN)
stamp = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
log = [line.split() for line in git("log", "--format=%ct %H", MAIN).decode().splitlines()][::-1]
times = [int(t) for t, _ in log]

late = [r for r in ledger.load("microsoft/vscode") if rules.accepted(r, "main") is not None and "closedAt" in r and r.get("verifiedAt", "") > r["closedAt"]]
by_index = collections.defaultdict(list)
for r in late:
    by_index[log[bisect.bisect_left(times, stamp(r["closedAt"])) - 1][1]].append(r)
blob = {c: git("ls-tree", c, "index-vscode.json").decode().split()[2] for c in by_index}
git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin", data="\n".join(set(blob.values())).encode() + b"\n")
had = changed = missing = 0
for c, rows in by_index.items():
    index = {x["number"]: x for x in json.loads(git("cat-file", "blob", blob[c]))["rows"]}
    for r in rows:
        then = index.get(r["number"], {}).get("verifyVerdict")
        missing += r["number"] not in index
        had += then is not None
        changed += then is not None and then != r["verifyVerdict"]
out = dict(checked_again_after_the_close=len(late), had_a_verdict_before=had, not_in_that_index=missing, verdict_changed_later=changed)
(ROOT / "results" / "verdict_history.json").write_text(json.dumps(out, indent=1) + "\n")
print(out)
