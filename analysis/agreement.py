"""A second person reads 100 cases, and this says how far they agree with the fixed rules.

  python analysis/agreement.py draw      writes labels/second_reader.csv: 100 links and two empty columns. It will not overwrite a sheet that has answers in it
  python analysis/agreement.py report    once the sheet is filled: Cohen's kappa with a 95% range -> results/agreement.json

The sheet holds links only. The person never sees the agent's number, the agent's reason or what the rules decided. This file knows all three, so do not show it to them.
Half of the cases are ones the rules call accepted and half are not. The report gives kappa on the sheet as it is, and again with each half weighted to its true size.
"""
import csv, json, sys
import numpy as np
import ledger, rules
from run import plain_click
from stats import resample

SHEET, EACH, SEED = ledger.ROOT / "labels" / "second_reader.csv", 50, 20261226
SHOWN = 330214  # told in the paper, so not blind
ANSWERS = {"1": "duplicate", "2": "fixed", "3": "judgement", "4": "open", "5": None}
idle = lambda r: plain_click(r) and "closedByPr" not in r and "closedByCommit" not in r


def cases():
    return {r["number"]: r for r in ledger.load(ledger.FIRST[0]) if rules.accepted(r, "main") is not None}


def pick(all_cases):
    rng, chosen = np.random.default_rng(SEED), []
    for side in (True, False):
        pool = sorted(n for n, r in all_cases.items() if rules.accepted(r, "main") is side and n != SHOWN)
        chosen += list(rng.choice(pool, EACH, replace=False))
    return [int(n) for n in rng.permutation(chosen)]


def draw():
    if SHEET.exists() and any(r["answer"].strip() for r in csv.DictReader(SHEET.open(newline="", encoding="utf-8-sig"))):
        sys.exit(f"{SHEET.name} has answers in it, so it stays as it is.")
    with SHEET.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "link", "answer", "note"])
        for i, n in enumerate(pick(cases()), 1): w.writerow([i, f"https://github.com/{ledger.FIRST[0]}/issues/{n}", "", ""])
    print("wrote", SHEET.relative_to(ledger.ROOT))


def kappa(a, b, weight=None):
    """Cohen's kappa for two yes or no readings: how much they agree beyond what their own rates of yes would give by chance."""
    a, b = np.asarray(a, bool), np.asarray(b, bool); w = np.ones(len(a)) if weight is None else np.asarray(weight, float); w = w / w.sum()
    seen = w[a == b].sum(); p, q = w[a].sum(), w[b].sum(); chance = p * q + (1 - p) * (1 - q)
    return float((seen - chance) / (1 - chance)) if chance < 1 else float("nan")


def compare(answers, all_cases):
    """answers: issue number -> 1 to 5. Unsure answers are counted and left out."""
    read = {n: ANSWERS[a] for n, a in answers.items()}
    kept = [n for n in read if read[n]]
    rule = np.array([rules.accepted(all_cases[n], "main") for n in kept], bool)
    person = np.array([read[n] == rules.reason(all_cases[n]) for n in kept], bool)  # they went along when the close they read is the close the agent proposed
    total = {s: sum(rules.accepted(r, "main") is s for r in all_cases.values()) for s in (True, False)}
    size = {s: max(1, int((rule == s).sum())) for s in (True, False)}
    weight = np.array([total[bool(x)] / size[bool(x)] for x in rule])
    clicks = [i for i, n in enumerate(kept) if idle(all_cases[n]) and not rule[i]]
    return dict(answered=len(read), unsure=len(read) - len(kept), compared=len(kept), same=int((rule == person).sum()),
                table=dict(both_accepted=int((rule & person).sum()), only_rules=int((rule & ~person).sum()), only_person=int((~rule & person).sum()), neither=int((~rule & ~person).sum())),
                kappa=kappa(rule, person), kappa_range=resample(lambda i: kappa(rule[i], person[i]), len(kept)),
                kappa_weighted=kappa(rule, person, weight), kappa_weighted_range=resample(lambda i: kappa(rule[i], person[i], weight[i]), len(kept)),
                accepted_by_rules=total[True] / sum(total.values()), accepted_if_the_person_is_right=float(np.average(person, weights=weight)),
                plain_clicks=len(clicks), plain_clicks_read_as_going_along=int(person[clicks].sum()) if clicks else 0)


def report():
    all_cases, answers, wrong = cases(), {}, []
    for r in csv.DictReader(SHEET.open(newline="", encoding="utf-8-sig")):
        a = r["answer"].strip()
        if a: answers[int(r["link"].rsplit("/", 1)[1])] = a
        if a and a not in ANSWERS: wrong.append(r["case"])
    if wrong: sys.exit("Answers have to be 1, 2, 3, 4 or 5. Look at case " + ", ".join(wrong) + ".")
    if set(answers) - set(all_cases): sys.exit("A link was changed: " + ", ".join(map(str, set(answers) - set(all_cases))))
    if len(answers) < 2 * EACH: sys.exit(f"{len(answers)} of {2 * EACH} cases have an answer. Fill in the rest first, so nobody can stop when the number looks good.")
    out = compare(answers, all_cases)
    (ledger.ROOT / "results" / "agreement.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"draw": draw, "report": report}[sys.argv[1] if len(sys.argv) > 1 else "report"]()
