"""Download and read the VS Code Sweeper ledger at one pinned commit.

The source has no licence, so nothing it holds is saved in this repository: records go to .raw/ (git-ignored)
and only counts leave it. People's account names are replaced by numbers as soon as a record is read.

  python analysis/ledger.py first     fetch microsoft/vscode
  python analysis/ledger.py second    fetch the other repositories (only after docs/RULES.md is committed)
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / ".raw" / "ledger"
URL = "https://github.com/egamma/vscodesweeper-state.git"
COMMIT = "29d967627fb8d871b7ca617ccf9af3a0933511ad"
FIRST = ["microsoft/vscode"]
SECOND = ["microsoft/monaco-editor", "microsoft/vscode-eslint", "microsoft/vscode-languageserver-node",
          "microsoft/vscode-livepreview", "microsoft/vscode-pull-request-github",
          "microsoft/vscode-python-environments", "microsoft/vscode-python", "microsoft/vscode-remote-release"]
KEEP = """number triageAction previousTriageAction closeReason proposedLabel confidence reviewedAt itemCreatedAt engine
currentState stateReason closedAt closerRole closedLabels proposedCommentUsed autoClosedAt autoObjectedAt
dismissedAt dismissedKind closeVerdict priorCloseVerdict reopenedAt fixedSha
verifyVerdict verifiedAt verifyEngine verifyCanonicalKind verifyCanonical verifyCanonicalRepo refutedBefore canonical closedDuplicateOf closedDuplicateOfRepo
closedByPr closedByCommit policyHash""".split()


def git(*args, data=None):
    return subprocess.run(["git", *args], cwd=STORE, input=data, capture_output=True, check=True).stdout


def objects(repo):
    """Blob ids of every record of one repository, in file order."""
    lines = git("ls-tree", "-r", COMMIT, f"records/{repo}/items/").decode().splitlines()
    return [line.split("\t")[0].split()[2] for line in lines if line.endswith(".md")]


def fetch(repos):
    STORE.mkdir(parents=True, exist_ok=True)
    if not (STORE / ".git").exists():
        git("init", "-q")
        git("remote", "add", "origin", URL)
        git("config", "remote.origin.promisor", "true")
        git("config", "remote.origin.partialclonefilter", "blob:none")
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT)
    for repo in repos:  # one request per repository, not one per issue
        ids = objects(repo)
        git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head",
            "--filter=blob:none", "--stdin", data="\n".join(ids).encode() + b"\n")
        print(repo, len(ids), "records")


def front_matter(text):
    out = {}
    for line in text.split("\n---\n", 1)[0].split("\n")[1:]:  # a value may hold "---", so only a whole line ends it
        m = re.match(r"([A-Za-z]\w*): ?(.*)$", line)
        if m:
            value = m.group(2)
            out[m.group(1)] = json.loads(value) if value.startswith('"') else value
    return out


def load(repo, people=None):
    """Every record of one repository, with only the fields the analysis uses and no account names.
    Pass one dictionary to several calls to give a person the same number in every repository."""
    blob = git("cat-file", "--batch", data="\n".join(objects(repo)).encode() + b"\n")
    rows, people, at = [], {} if people is None else people, 0
    while at < len(blob):
        end = blob.index(b"\n", at)
        size = int(blob[at:end].split()[2])
        raw = front_matter(blob[end + 1:end + 1 + size].decode())
        at = end + 2 + size
        row = {k: raw[k] for k in KEEP if raw.get(k) not in (None, "", "none")}
        row.update(repo=repo, number=int(raw["number"]), confidence=float(raw["confidence"]))
        who = raw.get("closedBy") if raw.get("currentState") == "closed" else raw.get("dismissedBy")
        row["person"] = people.setdefault(who, len(people)) if who else None
        rows.append(row)
    return rows


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "first"
    fetch({"first": FIRST, "second": SECOND}[which])
