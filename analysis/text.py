"""The text the models may read, as docs/AFTER_PLAN.md sets it out: each proposal as the ledger showed it at the last commit before
the person decided, with the agent's confidence, account names, dates and issue numbers taken out.

  python analysis/text.py    writes .raw/text/cases.jsonl (git-ignored). Needs gh, about 1,900 calls the first time.
"""
import collections, json, re, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
import ledger, rules
from run import plain_click

HOME = ledger.ROOT / ".raw" / "text"
CUT = "2026-10-01"
STATE = "egamma/vscodesweeper-state"
# Accounts that are also a product, a shell or a plain word, and values of the field that are no account. Everything else is taken out.
WORDS = {"copilot", "zsh", "unknown", "write", "curve", "str", "unassigned", "reporter", "author", "other", "none"}
SECTIONS = ("Summary", "Change summary", "Best solution", "Vision fit", "Proposed action", "Auto-fix candidate", "Evidence")


def when(r):
    return r.get("closedAt", r.get("dismissedAt"))


def raw_records(repo):
    """The record text of every issue in one repository, by number."""
    blob, at, out = ledger.git("cat-file", "--batch", data="\n".join(ledger.objects(repo)).encode() + b"\n"), 0, {}
    while at < len(blob):
        end = blob.index(b"\n", at); size = int(blob[at:end].split()[2])
        text = blob[end + 1:end + 1 + size].decode(); at = end + 2 + size
        out[int(ledger.front_matter(text)["number"])] = text
    return out


def before(repo, r):
    """The record at the last commit before the decision, or None when there was none."""
    path = f"records/{repo}/items/{r['number']}.md"
    keep = HOME / "before" / f"{repo.split('/')[1]}-{r['number']}.md"
    if not keep.exists():
        ask = f"repos/{STATE}/commits?sha=state&path={path}&per_page=1&until={when(r)}"
        found = json.loads(subprocess.run(["gh", "api", ask], capture_output=True, text=True, check=True).stdout)
        text = urllib.request.urlopen(f"https://raw.githubusercontent.com/{STATE}/{found[0]['sha']}/{path}", timeout=60).read().decode() if found else ""
        keep.parent.mkdir(parents=True, exist_ok=True); keep.write_text(text)
    return keep.read_text() or None


def account_names(records):
    names = set()
    for text in records:
        for m in re.findall(r'^(?:owner|\w+By): "?([^"\n]+)"?$', text, re.M):
            names |= {n.lower() for n in m.split(", ") if re.fullmatch(r"[A-Za-z\d][A-Za-z\d-]{2,}", n)}
    return names


def clean(text, names):
    """What the agent wrote, without its confidence and without anything that points to a person, a date or an issue."""
    front, body = ledger.front_matter(text), text.split("\n---\n", 1)[1]
    title = re.search(r"^# Issue #\d+ — (.*)$", body, re.M)
    parts = {h: b for h, b in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", body, re.M | re.S)}
    out = [f"Title: {title.group(1).strip() if title else ''}", f"Reason to close: {front.get('closeReason') or 'none given'}"]
    out += [f"{h}:\n{parts[h].strip()}" for h in SECTIONS if h in parts]
    t = "\n\n".join(out).split("\n---\nReviewed by")[0]
    t = re.sub(r"^- \*\*Confidence:\*\*.*\n?", "", t, flags=re.M)
    t = re.sub(r"\[[^\]]*\]\((https?://[^)]+)\)", r"\1", t)
    for kind, name in (("issues|discussions", "issue link"), ("pull", "pull request link"), ("commit|commits", "commit link")):
        t = re.sub(rf"https?://github\.com/[\w.-]+/[\w.-]+/(?:{kind})/[\w#?=&./-]*\w", name, t)
    t = re.sub(r"https?://github\.com/(?!microsoft\b|github\b)[\w-]+", "https://github.com/someone", t)
    t = re.sub(r"[\w.+-]+@[\w-]+\.[A-Za-z][\w.]*", "an email address", t)
    t = re.sub(r"(/Users/|/home/|[A-Za-z]:\\+Users\\+)[^/\\\s`\"']+", r"\1someone", t)
    t = re.sub(r"(?<![\w/`.])@(?!vscode\b|types\b|microsoft\b|github\b)[A-Za-z\d][A-Za-z\d-]+(?![\w/])", "someone", t)
    t = re.sub(r"[A-Za-z\d][A-Za-z\d-]*", lambda m: "someone" if m.group().lower() in names else m.group(), t)
    t = re.sub(r"(?:[\w.-]+/[\w.-]+)?#\d{2,}", "issue link", t)
    t = re.sub(r"\b20\d\d-\d\d-\d\d(?:T[\d:.]+Z?)?\b", "a date", t)
    t = re.sub(r"\b(?=[a-f\d]*\d)(?=[a-f\d]*[a-f])[a-f\d]{7,40}\b|\b\d{5,}\b", "", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def main():
    people, cases, count = {}, [], collections.Counter()
    raw = {repo: raw_records(repo) for repo in ledger.FIRST + ledger.SECOND}
    names = account_names(t for x in raw.values() for t in x.values()) - WORDS
    for repo in raw:
        rows = [r for r in ledger.load(repo, people) if rules.human_decided(r)]
        with ThreadPoolExecutor(8) as pool:
            texts = list(pool.map(lambda r: before(repo, r), rows))
        side = "first" if repo in ledger.FIRST else "second"
        for r, then in zip(rows, texts):
            now = raw[repo][r["number"]]
            if when(r) < r["reviewedAt"]: count[side, "stored review is later than the decision"] += 1; continue
            if then is None: count[side, "no earlier version"] += 1; continue
            a, b = ledger.front_matter(then), ledger.front_matter(now)
            if a["reviewedAt"] != b["reviewedAt"] or float(a["confidence"]) != r["confidence"]: count[side, "another review at the time"] += 1; continue
            count[side, "kept"] += 1
            count[side, "text changed after the decision"] += clean(then, names) != clean(now, names)
            main, strict = rules.accepted(r, "main"), rules.accepted(r, "strict")
            by_fix = "closedByPr" in r or "closedByCommit" in r
            cases.append(dict(id=f"{repo.split('/')[1]}-{r['number']}", set=side, repo=repo, project=repo.split("/")[1], text=clean(then, names), confidence=r["confidence"],
                              main=main, strict=strict, kind=rules.reason(r), person=r["person"], reviewed=r["reviewedAt"], decided=when(r), idle=plain_click(r) and not by_fix))
    (HOME / "cases.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases))
    (HOME / "texts.jsonl").write_text("".join(json.dumps(dict(project=c["project"], text=c["text"])) + "\n" for c in cases))  # all that leaves this computer
    left = [c["id"] for c in cases if re.search(r"(?i)confidence:?\W+0?\.\d", c["text"])]
    out = {f"{a}: {b}": n for (a, b), n in sorted(count.items())}
    (HOME / "counts.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1)); print(len(names), "account names taken out;", len(left), "texts that may still show the number:", left[:5])


if __name__ == "__main__":
    main()
