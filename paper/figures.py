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
R = {k: json.loads((ROOT / "results" / f"{k}.json").read_text()) for k in ("first", "second", "after", "calibration")}
INK, SOFT, RED, PAD, RULE = "#1f2a30", "#55646b", "#c23a2a", "#eef3e7", "#d5e0ca"
for f in (ROOT / "fonts").glob("FamiljenGrotesk-*.ttf"):
    fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Familjen Grotesk", "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": SOFT,
                     "ytick.color": SOFT, "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.facecolor": PAD, "pdf.fonttype": 42, "svg.hashsalt": "x",
                     "axes.spines.top": False, "axes.spines.right": False, "xtick.major.width": .6, "ytick.major.width": .6, "axes.unicode_minus": True})
TILT = {False: 9.4, True: 9.9}  # the dashed line as drawn, in degrees
WEB = False  # the slides use the same figures drawn smaller, so the lettering comes out larger
size = lambda w, h: (w * .8, h * .86) if WEB else (w * 5.5 / 6.5, h * .84)  # the text of the paper is 5.5 inches wide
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
    fig, (top, low) = plt.subplots(2, 1, figsize=size(6.5, 5.9 if WEB else 4.2), height_ratios=[2.6 if WEB else 2.35, 1], sharex=True)
    fig.subplots_adjust(.13 if WEB else .115, .1 if WEB else .13, .995, .99, hspace=.06)
    wide = 4 if WEB else 5
    stack(top, a["marks"], wide, 3.7 if WEB else 2.7)
    hi = max(m["accepted"] for m in a["marks"]) // wide + (27 if WEB else 31); lo = max(m["rejected"] for m in a["marks"]) // wide + 3
    top.set_ylim(-lo, hi); top.set_yticks([]); top.spines["left"].set_visible(False); top.spines["bottom"].set_visible(False)
    top.tick_params(bottom=False); top.axhline(0, color=INK, lw=.8, zorder=2)
    pad(top, np.arange(.6, 1.0, .05), range(-10, hi, 10))
    b = one["bar"]
    for x, s, what, ha in ((.888, b["below"], "when it said less", "right"), (.902, b["at_or_above"], "at 90% or more", "left")):
        top.text(x, hi - 1.5, f"{s['share']:.0%}", fontsize=30, fontname=BOLD, ha=ha, va="top")
        top.text(x, hi - (14.8 if WEB else 17.6), f"of {s['n']:,} accepted\n{what}", fontsize=8.5, ha=ha, va="top", linespacing=1.25)
    top.axvline(.895, color=INK, lw=.8, ls=(0, (4, 3)), zorder=1)
    top.text(.615, 9.5 if WEB else 8, "Each dot: people went along with it", fontsize=8.5, va="center"); top.text(.615, -8.2 if WEB else -6.6, "Each cross: they did something else", fontsize=8.5, color=RED, va="center")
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
    fig, ax = plt.subplots(figsize=(2.68, 1.45)); fig.subplots_adjust(.15, .125, .995, .97)
    for i, (k, v) in enumerate(m.items()):
        ax.bar(i, v["share"], width=.78, color=INK, zorder=2); ax.text(i, v["share"] + .025, f"{v['share']:.0%}", ha="center", fontname=BOLD, fontsize=8.5)
        ax.text(i, .035, f"{v['proposals']:,}", ha="center", color="white", fontsize=6)
    ax.set_xticks(range(len(m)), [names[k[-2:]] for k in m]); ax.tick_params(axis="x", length=0, labelcolor=INK); ax.set_ylim(0, 1.09); ax.set_yticks([0, .5, 1]); ax.yaxis.set_major_formatter(pct)
    pad(ax, None, [.25, .5, .75, 1]); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0); save(fig, "months")


def prompts():
    """One dot per version of the prompt: the share of its proposals at 90% or more. The rule for 90% can be read from August 17 on."""
    import datetime as dt
    day = lambda t: dt.date.fromisoformat(t).toordinal()
    V = [v for v in R["after"]["prompts"]["all"] if v["proposals"] >= 30]; P = R["after"]["prompts"]
    fig, ax = plt.subplots(figsize=(2.68, 1.45)); fig.subplots_adjust(.15, .125, .985, .97)
    x = [(day(v["first"]) + day(v["last"])) / 2 for v in V]; end = day("2026-12-31")
    ax.axvspan(day("2026-08-17"), end, color=RULE, alpha=.75, lw=0, zorder=0); ax.plot(x, [v["share"] for v in V], color=SOFT, lw=.7, zorder=2)
    ax.scatter(x, [v["share"] for v in V], s=[8 + v["proposals"] * .11 for v in V], color=INK, edgecolor=PAD, linewidth=.8, zorder=3)
    for k, dx, dy, ha in (("low", 5, -.005, "left"), ("high", -4, .055, "right")):
        i = next(j for j, v in enumerate(V) if v["version"] == P[k]["version"]); ax.text(x[i] + dx, V[i]["share"] + dy, f"{V[i]['share']:.0%}", fontname=BOLD, fontsize=8.5, ha=ha, va="center")
    ax.text(end - 3, .3, "same rule for 90%\nin all of these", fontsize=7.5, ha="right", va="center", linespacing=1.15)
    ax.set_xlim(day("2026-06-20"), end); ax.set_ylim(0, 1.09); ax.set_yticks([0, .5, 1]); ax.yaxis.set_major_formatter(pct)
    ax.set_xticks([day(f"2026-{m:02}-15") for m in range(7, 13)], ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]); ax.tick_params(axis="x", length=0, labelcolor=INK); ax.tick_params(axis="y", length=0)
    pad(ax, None, [.25, .5, .75, 1]); ax.spines["left"].set_visible(False); save(fig, "prompts")


def second():
    two, a = R["second"], R["after"]
    fig, ax = plt.subplots(figsize=size(6.5, 1.55)); fig.subplots_adjust(.01, .3, .995, .97)
    stack(ax, a["marks_second"], 4, 13)
    ax.axhline(0, color=INK, lw=.8, zorder=2); ax.set_xlim(.835, .997); ax.set_ylim(-2.6, 7.4); ax.set_yticks([]); ax.xaxis.set_major_formatter(pct)
    pad(ax, np.arange(.84, 1.0, .01), range(-2, 8, 2)); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False); ax.tick_params(axis="x", length=0)
    s = two["rules"]["main"]
    ax.text(.838, 5.6, f"{s['accepted']} accepted", fontsize=12, fontname=BOLD, va="center"); ax.text(.838, -1.4, f"{s['rejected']} not", fontsize=12, fontname=BOLD, color=RED, va="center")
    ax.set_xlabel("How sure the agent said it was", labelpad=1.5); save(fig, "second")


def text():
    """The text test: every model and the agent's number on the same later cases, then the smaller projects, then what was said against what happened."""
    t = R["after"]["text"]; rows = [("The agent's own number", None), ("Main model: meaning", "vectors"), ("Words", "words"), ("Language model, asked", "asked"), ("Kind of reason alone", "reason")]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=size(6.5, 2.6)); fig.subplots_adjust(0, .175, 1, .8)
    for ax, (left, wide) in zip((a, b, c), ((.245, .215), (.472, .215), (.775, .22))): ax.set_position([left, .175, wide, .625])
    y = -np.arange(len(rows), dtype=float)
    for ax, g, name in ((a, t["test"], f"VS Code, {t['test']['cases']} cases"), (b, t["second"], f"Smaller projects, {t['second']['cases']}")):
        for (_, k), v in zip(rows, y):
            score, r = (g["agent"], g["agent_range"]) if k is None else (g["models"][k]["score"], g["models"][k]["range"])
            ax.plot(r, [v] * 2, color=INK, lw=1.4, solid_capstyle="round")
            ax.scatter(score, v, s=34 if k is None else 24, marker="o" if k is None else "s", color=INK if k is None else PAD, zorder=3, edgecolor=PAD if k is None else INK, linewidth=1 if k is None else 1.2)
            ax.text(1.3, v, f"{score:.3f}", ha="right", va="center", fontsize=8, fontname=BOLD)
        ax.axvline(.5, color=RED, lw=1, zorder=1); ax.axvline(.7, color=SOFT, lw=.8, ls=(0, (4, 3)), zorder=1)
        ax.text(.56, .66, "coin flip", ha="right", fontsize=7.5, color=RED); ax.text(.66, .66, "fair", ha="left", fontsize=7.5, color=SOFT)
        ax.set_xlim(.18, 1.32); ax.set_xticks([.3, .5, .7, .9]); ax.set_ylim(y[-1] - .55, .55); pad(ax, [.2, .4, .6, .8]); ax.spines["left"].set_visible(False)
        ax.set_title(name, fontsize=8.5, fontname=BOLD, loc="left", pad=13); ax.tick_params(axis="y", length=0, labelcolor=INK)
    a.set_yticks(y, [r[0] for r in rows], fontsize=8.2); b.set_yticks([])
    for g, off, m in ((t["calibration"]["agent"], -.1, "o"), (t["calibration"]["model"], .1, "s")):
        x, agent = np.arange(len(g)) + off, m == "o"
        c.plot(np.arange(len(g)), [k["mean"] for k in g], color=INK if agent else SOFT, lw=1, ls=(0, (4, 3)), zorder=2)
        for q, k in zip(x, g): c.plot([q] * 2, k["range"], color=INK, lw=1.2, zorder=3, solid_capstyle="round")
        c.scatter(x, [k["share"] for k in g], s=28 if agent else 22, marker=m, color=INK if agent else PAD, zorder=4, edgecolor=PAD if agent else INK, linewidth=1 if agent else 1.2)
    c.text(-.3, .985 if not WEB else .97, "what the agent said", fontsize=7.5, ha="left", va="center", color=INK)
    c.set_xlim(-.4, 4.4); c.set_ylim(.58, 1.02); c.set_xticks([-.35, 4.35], ["least sure", "most sure"]); [q.set_ha(h) for q, h in zip(c.get_xticklabels(), ("left", "right"))]; c.set_yticks([.6, .7, .8, .9, 1]); c.yaxis.set_major_formatter(pct)
    c.tick_params(axis="x", length=0); pad(c, None, [.6, .7, .8, .9, 1])
    c.set_title("Said, and accepted", fontsize=8.5, fontname=BOLD, loc="left", pad=13); save(fig, "text")


def reliability():
    """What the agent said against what people did, on the same stated numbers, with the number of cases in each bin underneath."""
    K = R["calibration"]; panels = [("before", "VS Code, before the bot"), ("after", "VS Code, after"), ("second", "Smaller projects")]
    fig, axes = plt.subplots(2, 3, figsize=(5.5, 2.45), height_ratios=[4.2, 1], sharex=True, sharey="row"); fig.subplots_adjust(.112, .185, .995, .92, hspace=.07, wspace=.07)
    for (k, name), top, low in zip(panels, axes[0], axes[1]):
        B, s = K["diagram"][k], K["sets"][k]; x = np.array([.57, 1.0]); top.plot(x, x, color=SOFT, lw=1, ls=(0, (4, 3)), zorder=2)
        for b in B:
            few = b["n"] < 30  # under 30 cases a share says little, so the mark is hollow and has no range
            top.plot([b["stated"]] * 2, [b["stated"], b["share"]], color=RED, lw=3.2, alpha=.28, zorder=2, solid_capstyle="butt")
            if not few: top.plot([b["stated"]] * 2, b["range"], color=INK, lw=1.3, zorder=3, solid_capstyle="round")
            top.scatter(b["stated"], b["share"], s=20 if few else 30, color=PAD if few else INK, zorder=4, edgecolor=INK if few else PAD, linewidth=1)
        top.text(.99, .455, f"{s['ece']:.3f}", fontsize=17, fontname=BOLD, va="center", ha="right"); top.text(.99, .362, "calibration error", fontsize=8, va="center", ha="right")
        top.set_title(name, fontsize=9, fontname=BOLD, loc="left", pad=4); pad(top, np.arange(.6, 1.01, .1), np.arange(.4, 1.01, .1))
        low.bar([(b["low"] + b["high"]) / 2 for b in B], [b["n"] / s["cases"] for b in B], width=.052, color=INK, zorder=2)
        for b in B: low.text((b["low"] + b["high"]) / 2, b["n"] / s["cases"] + .05, f"{b['n']:,}", ha="center", fontsize=6.8, color=INK)
        pad(low, np.arange(.6, 1.01, .1)); low.set_ylim(0, 1.02); low.set_yticks([]); low.spines["left"].set_visible(False)
        low.set_xlim(.565, 1.005); low.set_xticks([.6, .7, .8, .9]); low.xaxis.set_major_formatter(pct); top.tick_params(bottom=False); top.spines["bottom"].set_visible(False)
    a = axes[0][0]; a.set_ylim(.315, 1.06); a.set_yticks([.4, .5, .6, .7, .8, .9, 1]); a.yaxis.set_major_formatter(pct); a.set_ylabel("Share accepted"); axes[1][0].set_ylabel("Cases", labelpad=24)
    axes[0][0].text(.612, .63, "if it meant what it says", fontsize=7.2, color=SOFT, rotation=32.3, rotation_mode="anchor", va="bottom")
    axes[1][1].set_xlabel("How sure the agent said it was"); save(fig, "reliability")


def bought():
    """Left: the share accepted above each bar. Right: the 90% bar by month of decision, beside what the log up to then had promised."""
    K = R["calibration"]; fig, (a, b) = plt.subplots(1, 2, figsize=(5.5, 2.2), sharey=True, width_ratios=[1.25, 1]); fig.subplots_adjust(.112, .195, .995, .905, wspace=.06)
    x = np.array([.795, .995]); a.plot(x, x, color=SOFT, lw=1, ls=(0, (4, 3)), zorder=2); a.text(.9935, .9865, "what the bar says", fontsize=7.5, color=SOFT, rotation=21.5, rotation_mode="anchor", va="top", ha="right")
    for k, name, mark, at in (("second", "Smaller projects", "s", (.801, .9)), ("first", "VS Code", "o", (.801, .782))):
        B = [v for v in K["bars"][k] if v["n"] >= 30]; X = [v["bar"] for v in B]
        a.fill_between(X, [v["range"][0] for v in B], [v["range"][1] for v in B], color=INK, alpha=.13, lw=0, zorder=1)
        a.plot(X, [v["rate"] for v in B], color=INK, lw=1.3, zorder=3)
        a.scatter(X[::5], [v["rate"] for v in B][::5], s=26, marker=mark, color=INK if mark == "o" else PAD, edgecolor=PAD if mark == "o" else INK, linewidth=1.1, zorder=4)
        a.text(*at, name, fontsize=8.5, fontname=BOLD, va="center")
    v = K["bars"]["first"][10]; a.annotate(f"a 90% bar\nbought {v['rate']:.0%}", (.9, v["rate"] - .006), (.905, .757), fontsize=8, va="center", ha="left", linespacing=1.15, arrowprops=dict(arrowstyle="-", color=INK, lw=.6, shrinkA=0, shrinkB=1, relpos=(0, .8)))
    a.set_xlim(.795, .996); a.set_ylim(.658, 1.008); a.set_yticks([.7, .8, .9, 1]); a.xaxis.set_major_formatter(pct); a.yaxis.set_major_formatter(pct); a.set_xticks([.8, .85, .9, .95]); a.set_ylabel("Share accepted above it"); a.set_xlabel("Where the bar is set")
    pad(a, np.arange(.8, 1, .05), np.arange(.7, 1.01, .05)); a.set_title("What a bar buys", fontsize=9, fontname=BOLD, loc="left", pad=5)
    M = {k: m for k, m in K["months"].items() if m["now"]}; names = dict(zip(["07", "08", "09", "10", "11", "12"], ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]))
    for i, (k, m) in enumerate(M.items()):
        n = m["now"]; b.plot([i, i], [n["low"], n["high"]], color=INK, lw=1.3, zorder=3, solid_capstyle="round"); b.scatter(i, n["rate"], s=32, color=INK, edgecolor=PAD, linewidth=1, zorder=4)
        if m["so_far"]: b.plot([i - .33, i + .33], [m["so_far"]["rate"]] * 2, color=RED, lw=1.8, zorder=2, solid_capstyle="butt")
    b.axhline(.9, color=SOFT, lw=1, ls=(0, (4, 3)), zorder=1); b.text(5.42, .904, "what the bar says", fontsize=7.5, color=SOFT, ha="right", va="bottom"); b.text(-.45, .674, "red: what the log had shown until then", fontsize=7.5, color=RED, va="center")
    b.set_xticks(range(len(M)), [names[k[-2:]] for k in M]); b.set_xlim(-.55, 5.5); b.tick_params(axis="y", length=0); b.spines["left"].set_visible(False); b.set_xlabel("Month of the decision")
    pad(b, None, np.arange(.7, 1.01, .05)); b.set_title("The 90% bar on VS Code", fontsize=9, fontname=BOLD, loc="left", pad=5); save(fig, "bought")


if __name__ == "__main__":
    for f in (flow, marks, reliability, scores, months, prompts, second, bought, text): f()
    WEB = True
    for f in (flow, marks, scores): f()
    print("drew 9 figures for the paper and 3 for the slides")
