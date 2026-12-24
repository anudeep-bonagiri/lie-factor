"""The kill test in docs/KILL_TEST.md. Exits 1 when the project is dead."""
import sys
import numpy as np
import ledger, rules
from stats import auc, resample


def measure(rows, rule):
    rows = [r for r in rows if rules.accepted(r, rule) is not None]
    ok = np.array([rules.accepted(r, rule) for r in rows]); conf = np.array([r["confidence"] for r in rows])
    has = np.array([rules.second_score(r) is not None for r in rows])
    sec = np.array([rules.second_score(r) for r in rows if rules.second_score(r) is not None]); c2, o2 = conf[has], ok[has]
    lo, hi = resample(lambda i: auc(sec[i], o2[i]) - auc(c2[i], o2[i]), len(o2))
    return dict(cases=len(ok), accepted=int(ok.sum()), agent=auc(conf, ok), both=len(o2), second=auc(sec, o2),
                agent_same=auc(c2, o2), lead=auc(sec, o2) - auc(c2, o2), lo=lo, hi=hi)


rows = ledger.load("microsoft/vscode")
sets = {"strict": (rows, "strict"), "main": (rows, "main"), "loose": (rows, "loose"),
        "main, no agent comment": ([r for r in rows if not rules.used_comment(r)], "main")}
dead_number, leads = False, []
for name, (data, rule) in sets.items():
    m = measure(data, rule)
    print(f"{name:24} cases {m['cases']:5} accepted {m['accepted']:5}  agent {m['agent']:.3f} | both {m['both']:5} "
          f"agent {m['agent_same']:.3f} second {m['second']:.3f} lead {m['lead']:+.3f} [{m['lo']:+.3f}, {m['hi']:+.3f}]")
    dead_number |= m["agent"] > 0.65
    if name in ("strict", "main", "loose"):
        leads.append(m["lo"] > 0)
dead = dead_number or not any(leads)
print("DEAD" if dead else "ALIVE", f"(agent above 0.65: {dead_number}; lead holds under {sum(leads)} of 3)")
sys.exit(dead)
