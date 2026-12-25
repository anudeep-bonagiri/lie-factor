"""Draws every figure from results/*.json. A dot is a proposal people went along with, a red cross is one where they did something else."""
import json, logging
from pathlib import Path
import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent.parent
R = {k: json.loads((ROOT / "results" / f"{k}.json").read_text()) for k in ("first", "second", "after")}
INK, SOFT, RED, PAD, RULE = "#1f2a30", "#55646b", "#c23a2a", "#eef3e7", "#d5e0ca"
for f in (ROOT / "fonts").glob("FamiljenGrotesk-*.ttf"):
    fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Familjen Grotesk", "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": SOFT,
                     "ytick.color": SOFT, "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.facecolor": PAD, "pdf.fonttype": 42, "svg.hashsalt": "x",
                     "axes.spines.top": False, "axes.spines.right": False, "xtick.major.width": .6, "ytick.major.width": .6, "axes.unicode_minus": True})
TILT = {False: 9.4, True: 9.9}  # the dashed line as drawn, in degrees
WEB = False  # the slides use the same figures drawn smaller, so the lettering comes out larger
size = lambda w, h: (w * .8, h * .86) if WEB else (w, h)
BOLD = "Familjen Grotesk Bold"
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
pct = FuncFormatter(lambda v, _: f"{v:.0%}")


def pad(ax, dx=None, dy=None):
    """Pale squared paper behind the data."""
    if dx is not None: [ax.axvline(x, color=RULE, lw=.5, zorder=0) for x in dx]
    if dy is not None: [ax.axhline(y, color=RULE, lw=.5, zorder=0) for y in dy]
    ax.set_axisbelow(True)


def save(fig, name):
    if WEB: fig.savefig(ROOT / "gallery" / "fig" / f"{name}.svg", metadata=dict(Date=None), transparent=True)
    else: fig.savefig(ROOT / "paper" / "fig" / f"{name}.pdf", metadata=dict(CreationDate=None))
    plt.close(fig)


def flow():
    f = R["first"]["flow"]
    parts = [("A person on the team decided", f["human"], INK, "white"), ("A bot closed it", f["auto_closed"], "#8fa09a", INK),
             ("Still open", f["undecided"], "#c3d0bc", INK), ("Other closes", f["other_bot"] + f["reporter"] + f["gone"], "#dfe8d6", INK)]
    fig, ax = plt.subplots(figsize=size(6.5, 1.0)); fig.subplots_adjust(0.005, .03, .995, .97)
    x = 0
    for name, n, c, t in parts:
        ax.barh(0, n - 12, left=x, height=.62, color=c)
        ax.text(x + 30, .08, f"{n:,}", color=t, fontsize=14 if n > 500 else 11, fontname=BOLD, va="center")
        ax.text(x + 4, -.55, name, color=INK, fontsize=8, va="center")
        x += n
    ax.set_xlim(0, f["proposals"]); ax.set_ylim(-.75, .4); ax.axis("off"); save(fig, "flow")


def stack(ax, marks, wide, size, step=.01):
    """One mark per decision, stacked at the confidence the agent gave: accepted go up, refused go down."""
    rng = np.random.default_rng(7)
    for m in marks:
        for k, sign in (("accepted", 1), ("rejected", -1)):
            i = np.arange(m[k]); w = wide
            xs = m["confidence"] + ((i % w) - (w - 1) / 2) * step / (w + .6); ys = sign * (i // w + 1)
            xs, ys = xs + rng.normal(0, step * .012, len(i)), ys + rng.normal(0, .07, len(i))
            if sign > 0: ax.scatter(xs, ys, s=size, color=INK, lw=0, zorder=3)
            else: ax.scatter(xs, ys, s=size * 1.25, color=RED, marker="x", lw=.75, zorder=3)


def marks():
    one, a = R["first"], R["after"]
    fig, (top, low) = plt.subplots(2, 1, figsize=size(6.5, 5.9 if WEB else 5.0), height_ratios=[2.6 if WEB else 2.4, 1], sharex=True)
    fig.subplots_adjust(.13 if WEB else .105, .1 if WEB else .085, .995, .99, hspace=.06)
    stack(top, a["marks"], 4, 3.7)
    hi = max(m["accepted"] for m in a["marks"]) // 4 + (27 if WEB else 25); lo = max(m["rejected"] for m in a["marks"]) // 4 + 3
    top.set_ylim(-lo, hi); top.set_yticks([]); top.spines["left"].set_visible(False); top.spines["bottom"].set_visible(False)
    top.tick_params(bottom=False); top.axhline(0, color=INK, lw=.8, zorder=2)
    pad(top, np.arange(.6, 1.0, .05), range(-10, hi, 10))
    b = one["bar"]
    for x, s, what, ha in ((.888, b["below"], "when it said less", "right"), (.902, b["at_or_above"], "at 90% or more", "left")):
        top.text(x, hi - 1.5, f"{s['share']:.0%}", fontsize=30, fontname=BOLD, ha=ha, va="top")
        top.text(x, hi - (14.8 if WEB else 14.4), f"of {s['n']:,} accepted\n{what}", fontsize=8.5, ha=ha, va="top", linespacing=1.25)
    top.axvline(.895, color=INK, lw=.8, ls=(0, (4, 3)), zorder=1)
    top.text(.615, 9.5, "Each dot: people went along with it", fontsize=8.5, va="center"); top.text(.615, -8.2, "Each cross: they did something else", fontsize=8.5, color=RED, va="center")
    x = np.array([.6, 1.0]); low.plot(x, x, color=SOFT, lw=1, ls=(0, (4, 3)), zorder=2)
    low.text(.622, .672, "if the number meant what it says", fontsize=8, color=SOFT, rotation=TILT[WEB], rotation_mode="anchor", va="bottom")
    B = one["bands"]
    for k in B:
        low.plot([k["mean"]] * 2, k["range"], color=INK, lw=1.4, zorder=3, solid_capstyle="round")
    low.scatter([k["mean"] for k in B], [k["share"] for k in B], s=30, color=INK, zorder=4, edgecolor=PAD, linewidth=1)
    low.set_ylim(.44, 1.0); low.set_xlim(.605, .998); low.yaxis.set_major_formatter(pct); low.xaxis.set_major_formatter(pct)
    pad(low, np.arange(.6, 1.0, .05), np.arange(.5, 1.01, .1)); low.set_yticks([.5, .6, .7, .8, .9, 1]); low.set_ylabel("Share accepted"); low.set_xlabel("How sure the agent said it was")
    save(fig, "marks")


def scores():
    one, two, late = R["first"], R["second"], R["after"]
    rows = [("Main definition", one["rules"]["main"]), ("Strict: they posted its comment", one["rules"]["strict"]), ("Loose: closed for any reason", one["rules"]["loose"]),
            ("Closes without its comment", one["checks"]["no agent comment"]), ("Plain Close clicks left out", late["plain_click"]["without"]),
            ("Before the bot started closing", one["checks"]["before automatic closing"]), ("After the bot started closing", one["checks"]["after automatic closing"]),
            ("With what a bot closed again", late["bot_reclosed"]), ("Second set, smaller projects", two["rules"]["main"])]
    fig, (a, b) = plt.subplots(1, 2, figsize=size(6.5, 3.35), sharey=True, width_ratios=[1.25, 1]); fig.subplots_adjust(.305, .125, .99, .885, wspace=.08)
    y = -np.arange(len(rows), dtype=float); y[-1] -= .5
    for (name, s), v in zip(rows, y):
        last = v == y[-1]
        a.plot(s["agent_range"], [v] * 2, color=INK, lw=1.4, solid_capstyle="round"); a.scatter(s["agent"], v, s=34, color=INK, zorder=3, edgecolor=PAD, linewidth=1)
        a.text(1.135, v, f"{s['agent']:.3f}", ha="right", va="center", fontsize=8, fontname=BOLD)
        t = s["both"]; b.plot(t["lead_range"], [v] * 2, color=INK, lw=1.4, solid_capstyle="round")
        b.scatter(t["lead"], v, s=30, marker="s", color=PAD, zorder=3, edgecolor=INK, linewidth=1.3)
        b.text(.635, v, f"{t['lead']:+.3f}".replace("-", "\u2212"), ha="right", va="center", fontsize=8, fontname=BOLD)
    a.set_yticks(y, [r[0] for r in rows], fontsize=8.5); [q.tick_params(axis="y", length=0, labelcolor=INK) for q in (a, b)]
    a.axvline(.5, color=RED, lw=1, zorder=1); b.axvline(0, color=RED, lw=1, zorder=1)
    a.axvline(.7, color=SOFT, lw=.8, ls=(0, (4, 3)), zorder=1)
    a.set_xlim(.34, 1.145); b.set_xlim(-.16, .645); a.set_xticks([.4, .5, .6, .7, .8, .9]); b.set_xticks([0, .2, .4], ["0", "+0.2", "+0.4"])
    pad(a, [.4, .6, .8, .9]); pad(b, [-.1, .1, .2, .3, .4])
    for q in (a, b): q.spines["left"].set_visible(False); q.axhline((y[-1] + y[-2]) / 2, color=SOFT, lw=.6)
    a.text(.5, .75, "coin flip", ha="center", fontsize=7.5, color=RED); a.text(.7, .75, "fair", ha="center", fontsize=7.5, color=SOFT); b.text(0, .75, "no lead", ha="center", fontsize=7.5, color=RED)
    a.set_ylim(y[-1] - .6, .62); a.set_title("Score of the agent's own number", fontsize=9, fontname=BOLD, loc="left", pad=13); b.set_title("Lead of the second AI", fontsize=9, fontname=BOLD, loc="left", pad=13)
    save(fig, "scores")


def months():
    m = R["first"]["months"]; names = dict(zip(["06", "07", "08", "09", "10", "11", "12"], ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]))
    fig, ax = plt.subplots(figsize=size(6.5, 2.0)); fig.subplots_adjust(.07, .2, .995, .97)
    for i, (k, v) in enumerate(m.items()):
        ax.bar(i, v["share"], width=.62, color=INK, zorder=2); ax.text(i, v["share"] + .025, f"{v['share']:.0%}", ha="center", fontname=BOLD, fontsize=10.5)
        ax.text(i, .035, f"{v['proposals']:,}", ha="center", color="white", fontsize=7.5)
    ax.set_xticks(range(len(m)), [names[k[-2:]] for k in m]); ax.tick_params(axis="x", length=0, labelcolor=INK); ax.set_ylim(0, 1.09); ax.set_yticks([0, .5, 1]); ax.yaxis.set_major_formatter(pct)
    pad(ax, None, [.25, .5, .75, 1]); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0); save(fig, "months")


def second():
    two, a = R["second"], R["after"]
    fig, ax = plt.subplots(figsize=size(6.5, 1.75)); fig.subplots_adjust(.02, .235, .995, .98)
    stack(ax, a["marks_second"], 4, 17)
    ax.axhline(0, color=INK, lw=.8, zorder=2); ax.set_xlim(.835, .997); ax.set_ylim(-2.4, 7.2); ax.set_yticks([]); ax.xaxis.set_major_formatter(pct)
    pad(ax, np.arange(.84, 1.0, .01), range(-2, 8, 2)); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False); ax.tick_params(axis="x", length=0)
    s = two["rules"]["main"]
    ax.text(.838, 5.6, f"{s['accepted']} accepted", fontsize=13, fontname=BOLD, va="center"); ax.text(.838, -1.3, f"{s['rejected']} not", fontsize=13, fontname=BOLD, color=RED, va="center")
    ax.set_xlabel("How sure the agent said it was"); save(fig, "second")


def text():
    """The text test: every model and the agent's number on the same later cases, then the smaller projects, then what was said against what happened."""
    t = R["after"]["text"]; rows = [("The agent's own number", None), ("Main model: meaning", "vectors"), ("Words", "words"), ("Language model, only asked", "asked"), ("Kind of reason alone", "reason")]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=size(6.5, 2.0), width_ratios=[1.3, 1.3, 1.45]); fig.subplots_adjust(.215, .175, .995, .8, wspace=.1)
    at = c.get_position(); c.set_position([at.x0 + .055, at.y0, at.width - .055, at.height])
    y = -np.arange(len(rows), dtype=float)
    for ax, g, name in ((a, t["test"], f"VS Code, {t['test']['cases']} later cases"), (b, t["second"], f"Smaller projects, {t['second']['cases']} cases")):
        for (_, k), v in zip(rows, y):
            score, r = (g["agent"], g["agent_range"]) if k is None else (g["models"][k]["score"], g["models"][k]["range"])
            ax.plot(r, [v] * 2, color=INK, lw=1.4, solid_capstyle="round")
            ax.scatter(score, v, s=34 if k is None else 28, marker="o" if k is None else "s", color=INK if k is None else PAD, zorder=3, edgecolor=PAD if k is None else INK, linewidth=1 if k is None else 1.3)
            ax.text(1.235, v, f"{score:.3f}", ha="right", va="center", fontsize=8, fontname=BOLD)
        ax.axvline(.5, color=RED, lw=1, zorder=1); ax.axvline(.7, color=SOFT, lw=.8, ls=(0, (4, 3)), zorder=1)
        ax.text(.5, .66, "coin flip", ha="center", fontsize=7, color=RED); ax.text(.71, .66, "fair", ha="center", fontsize=7, color=SOFT)
        ax.set_xlim(.17, 1.25); ax.set_xticks([.3, .5, .7, .9]); ax.set_ylim(y[-1] - .55, .55); pad(ax, [.2, .3, .4, .6, .8, .9]); ax.spines["left"].set_visible(False)
        ax.set_title(name, fontsize=8.5, fontname=BOLD, loc="left", pad=12); ax.tick_params(axis="y", length=0, labelcolor=INK)
    a.set_yticks(y, [r[0] for r in rows], fontsize=8.2); b.set_yticks([])
    for g, off, col, face, m in ((t["calibration"]["agent"], -.09, INK, INK, "o"), (t["calibration"]["model"], .09, INK, PAD, "s")):
        x = np.arange(len(g)) + off
        c.plot(x, [k["mean"] for k in g], color=INK if m == "o" else SOFT, lw=1, ls=(0, (4, 3)), zorder=2)
        for q, k in zip(x, g): c.plot([q] * 2, k["range"], color=col, lw=1.1, zorder=3, solid_capstyle="round")
        c.scatter(x, [k["share"] for k in g], s=24, marker=m, color=face, zorder=4, edgecolor=PAD if m == "o" else INK, linewidth=.9 if m == "o" else 1.2)
    c.text(4.2, 1.0, "the agent said", fontsize=7, ha="right", va="bottom", color=INK); c.text(4.2, t["calibration"]["model"][-1]["mean"] - .012, "", fontsize=7)
    c.set_xlim(-.4, 4.4); c.set_ylim(.57, 1.03); c.set_xticks([0, 4], ["least sure fifth", "most sure fifth"], fontsize=7.5); c.set_yticks([.6, .7, .8, .9, 1]); c.yaxis.set_major_formatter(pct)
    c.tick_params(axis="x", length=0); [q.set_ha(h) for q, h in zip(c.get_xticklabels(), ("left", "right"))]; pad(c, None, [.6, .7, .8, .9, 1]); c.tick_params(axis="y", labelsize=7.5)
    c.set_title("Said (dashed) and accepted", fontsize=8.5, fontname=BOLD, loc="left", pad=12); save(fig, "text")


if __name__ == "__main__":
    for f in (flow, marks, scores, months, second, text): f()
    WEB = True
    for f in (flow, marks, scores): f()
    print("drew 6 figures for the paper and 3 for the slides")
