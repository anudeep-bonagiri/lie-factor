"""docs/media/ours-vs-theirs.png: the same 90% bar in July and in December, 1800 x 1200, from results/first.json."""
import json
import figures as f
import numpy as np
from matplotlib import pyplot as plt

m = json.loads((f.ROOT / "results" / "first.json").read_text())["months"]
fig = plt.figure(figsize=(9, 6), facecolor=f.PAD)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(0, 120); ax.axis("off")
for x in range(0, 181, 3): ax.axvline(x, color=f.RULE, lw=.9 if x % 15 == 0 else .4, zorder=0)
for y in range(0, 121, 3): ax.axhline(y, color=f.RULE, lw=.9 if y % 15 == 0 else .4, zorder=0)
ax.text(12, 109, "One AI agent. One bar: 90% sure.", fontsize=31, fontname=f.BOLD, va="center")
rng = np.random.default_rng(3)
for left, key, name in ((12, "2026-07", "July"), (100, "2026-12", "December")):
    over = round(100 * m[key]["share"])
    ax.text(left - 1, 82, f"{over}%", fontsize=88, fontname=f.BOLD, va="center")
    ax.text(left, 62.5, f"of its requests in {name}\ngot over the bar", fontsize=18.5, va="center", linespacing=1.25)
    n = np.arange(100); x = left + 2 + (n % 20) * 3.4 + rng.normal(0, .16, 100); y = 47 - (n // 20) * 8.2 + rng.normal(0, .16, 100)
    ax.scatter(x[:over], y[:over], s=62, color=f.INK, lw=0, zorder=3); ax.scatter(x[over:], y[over:], s=46, facecolor=f.PAD, edgecolor=f.RED, lw=1.5, zorder=3)
ax.text(12, 4.6, "Dots clear a 90% bar. Red rings would be held back. VS Code, 2026.", fontsize=13, color=f.SOFT, va="center")
out = f.ROOT / "docs" / "media" / "ours-vs-theirs.png"
fig.savefig(out, dpi=200, facecolor=f.PAD); plt.close(fig); print("wrote", out.name)
