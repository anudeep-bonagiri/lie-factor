"""Is your own agent's confidence worth a bar? Give it a CSV with a header and three columns: confidence, accepted, date.

  python analysis/your_log.py decisions.csv --bar 0.9

confidence is 0 to 1, accepted is 1 when a person went along with the agent and 0 when not, date is optional (YYYY-MM-DD).
"""
import argparse, csv, sys
import numpy as np
from stats import auc, resample

YES, NO = {"1", "true", "yes", "y"}, {"0", "false", "no", "n"}


def read(path):
    rows, skipped = [], 0
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if isinstance(v, str) or v is None}
            try:
                c, a = float(r["confidence"]), r["accepted"].lower()
            except (KeyError, ValueError):
                skipped += 1
                continue
            if not 0 <= c <= 1 or a not in YES | NO:
                skipped += 1
                continue
            rows.append((c, a in YES, r.get("date", "")[:7]))
    return rows, skipped


def report(rows, bar=.9):
    conf, ok = np.array([r[0] for r in rows]), np.array([r[1] for r in rows], bool)
    refused, hi, lines = int((~ok).sum()), conf >= bar, []
    lines.append(f"{len(ok)} decisions, {refused} refused.")
    if refused < 100:
        lines.append(f"Too few refused to trust the score below. Wait for about 100. You have {refused}.")
    if 0 < refused < len(ok):
        lo, hi_ = resample(lambda i: auc(conf[i], ok[i]), len(ok), draws=2000 if len(ok) < 20_000 else 200)
        lines.append(f"Score {auc(conf, ok):.3f} (95% range {lo:.3f} to {hi_:.3f}). 0.5 is a coin flip, 0.7 is fair.")
    for name, m in ((f"{bar:.2f} or more", hi), (f"under {bar:.2f}", ~hi)):
        if m.any():
            lines.append(f"{name}: said {conf[m].mean():.0%} on average, accepted {ok[m].mean():.0%} of {m.sum()}.")
    for month in sorted({r[2] for r in rows if r[2]}):
        m = np.array([r[2] == month for r in rows])
        lines.append(f"{month}: {hi[m].mean():.0%} of {m.sum()} were at the bar, {ok[m].mean():.0%} accepted.")
    return lines


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("csv"); p.add_argument("--bar", type=float, default=.9); a = p.parse_args()
    try:
        rows, skipped = read(a.csv)
    except (OSError, csv.Error) as e:
        sys.exit(f"Could not read {a.csv}: {e}")
    if not rows:
        sys.exit("No usable rows. The header needs confidence (from 0 to 1) and accepted (1 or 0), and date if you have it.")
    print("\n".join(report(rows, a.bar) + ([f"{skipped} rows could not be read and were left out."] if skipped else [])))
