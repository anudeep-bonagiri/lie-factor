"""Finds the commits the paper quotes by their messages and writes their ids to paper/commits.json.
Run it again after the history is rewritten: make paper does so by itself."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MESSAGES = {"kill": "Write the kill test before running it", "freeze": "Freeze the questions, definitions and code before opening the second set",
            "second": "Open the second set: the agent's number scores 0.865 there, so Q1 fails on it",
            "text": "Write the plan for the text test before running it"}


def find():
    log = [line.split(" ", 1) for line in subprocess.run(["git", "log", "--reverse", "--format=%H %s"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()]
    out, at = {}, {}
    for key, message in MESSAGES.items():
        hits = [i for i, (_, m) in enumerate(log) if m == message]
        if len(hits) != 1:
            sys.exit(f"{len(hits)} commits are called: {message}")
        out[key], at[key] = log[hits[0]][0][:7], hits[0]
    if not at["kill"] < at["freeze"] < at["second"] < at["text"]:
        sys.exit("The commits are not in the order the paper describes.")
    return out


if __name__ == "__main__":
    (ROOT / "paper" / "commits.json").write_text(json.dumps(find(), indent=1) + "\n")
    print("commits", find())
