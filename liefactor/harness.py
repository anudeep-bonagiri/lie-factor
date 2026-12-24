"""Runs inside the locked-down subprocess. Not imported by the rest of the package.

Usage: python -I harness.py SCRIPT OUT_JSON

Runs SCRIPT (code written by a model) with the Agg backend and writes what the
figure looked like at the moment it was saved: axis limits, scales, ticks,
every plotted point, and where each point sits on the axis (0 = bottom or
left edge, 1 = top or right edge). Nothing is read from the image.
"""
import json
import math
import os
import sys
import traceback

os.environ["MPLBACKEND"] = "Agg"
import matplotlib

matplotlib.use("Agg", force=True)
import matplotlib.figure as mfigure
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
from matplotlib.container import BarContainer

FIGURES = []      # every Figure ever created, so close() cannot hide one
SNAPSHOTS = []    # facts taken at each savefig call
SAVED = []        # file names passed to savefig


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _frac(ax, xs, ys):
    """Data points to axes fractions. Works for any scale, inverted or not."""
    out_x, out_y = [], []
    inv = ax.transAxes.inverted()
    for x, y in zip(xs, ys):
        if x is None or y is None:
            out_x.append(None)
            out_y.append(None)
            continue
        try:
            fx, fy = inv.transform(ax.transData.transform((x, y)))
            out_x.append(_num(fx))
            out_y.append(_num(fy))
        except Exception:
            out_x.append(None)
            out_y.append(None)
    return out_x, out_y


def _series(ax, kind, xs, ys, value_axis="y", label=""):
    xs = [_num(v) for v in xs]
    ys = [_num(v) for v in ys]
    fx, fy = _frac(ax, xs, ys)
    return {"kind": kind, "value_axis": value_axis, "label": str(label),
            "x": xs, "y": ys, "xfrac": fx, "yfrac": fy}


def _ticks(ax, which):
    axis = ax.xaxis if which == "x" else ax.yaxis
    lo, hi = sorted(ax.get_xlim() if which == "x" else ax.get_ylim())
    other_x = ax.get_xlim()[0]
    other_y = ax.get_ylim()[0]
    out = []
    for pos, lab in zip(axis.get_majorticklocs(), axis.get_majorticklabels()):
        pos = _num(pos)
        if pos is None or pos < lo or pos > hi:
            continue
        pt = (pos, other_y) if which == "x" else (other_x, pos)
        fx, fy = _frac(ax, [pt[0]], [pt[1]])
        out.append({"pos": pos, "frac": fx[0] if which == "x" else fy[0],
                    "label": lab.get_text()})
    return out


def _axes_facts(ax):
    series = []
    for line in ax.get_lines():
        if line.get_transform() != ax.transData:
            continue  # axhline, axvline and other guide lines
        xs = line.get_xdata(orig=False)
        ys = line.get_ydata(orig=False)
        series.append(_series(ax, "line", xs, ys, label=line.get_label()))
    for cont in ax.containers:
        if not isinstance(cont, BarContainer):
            continue
        horizontal = getattr(cont, "orientation", "vertical") == "horizontal"
        xs, ys = [], []
        for r in cont.patches:
            if horizontal:
                xs.append(r.get_x() + r.get_width())
                ys.append(r.get_y() + r.get_height() / 2)
            else:
                xs.append(r.get_x() + r.get_width() / 2)
                ys.append(r.get_y() + r.get_height())
        series.append(_series(ax, "bar", xs, ys, "x" if horizontal else "y", cont.get_label()))
    for coll in ax.collections:
        if isinstance(coll, PathCollection):
            off = coll.get_offsets()
            if len(off):
                series.append(_series(ax, "scatter", off[:, 0], off[:, 1], label=coll.get_label()))
    return {
        "xlim": [_num(v) for v in ax.get_xlim()],
        "ylim": [_num(v) for v in ax.get_ylim()],
        "xscale": ax.get_xscale(),
        "yscale": ax.get_yscale(),
        "bounds": [round(float(v), 4) for v in ax.get_position().bounds],
        "xticks": _ticks(ax, "x"),
        "yticks": _ticks(ax, "y"),
        "title": ax.get_title(),
        "series": series,
    }


def figure_facts(fig):
    try:
        fig.canvas.draw()  # tick labels only exist after a draw
    except Exception:
        pass
    axes = [_axes_facts(ax) for ax in fig.get_axes()]
    return {"n_axes": len(axes), "size_inches": [float(v) for v in fig.get_size_inches()], "axes": axes}


_orig_init = mfigure.Figure.__init__
_orig_savefig = mfigure.Figure.savefig


def _init(self, *a, **k):
    _orig_init(self, *a, **k)
    FIGURES.append(self)


def _savefig(self, fname, *a, **k):
    result = _orig_savefig(self, fname, *a, **k)
    try:
        SNAPSHOTS.append(figure_facts(self))
        if isinstance(fname, (str, os.PathLike)):
            SAVED.append(os.fspath(fname))
    except Exception:
        traceback.print_exc()
    return result


plt.switch_backend("Agg")  # load Agg for real before backend switching is turned off
mfigure.Figure.__init__ = _init
mfigure.Figure.savefig = _savefig
plt.show = lambda *a, **k: None
plt.close = lambda *a, **k: None          # keep the figure readable after the script ends
matplotlib.use = lambda *a, **k: None     # a script may ask for a screen backend
plt.switch_backend = lambda *a, **k: None


def main():
    script_path, out_path = sys.argv[1], sys.argv[2]
    result = {"ok": False, "error": None, "source": None, "figure": None,
              "saved_file": None, "n_figures": 0, "modules": []}
    try:
        with open(script_path) as f:
            code = f.read()
        exec(compile(code, "model_script.py", "exec"), {"__name__": "__main__"})
    except SystemExit:
        pass
    except BaseException:
        result["error"] = traceback.format_exc(limit=3)[-1500:]
    result["n_figures"] = len(FIGURES)
    result["modules"] = sorted(m for m in ("seaborn", "plotly", "altair", "bokeh") if m in sys.modules)
    try:
        if SNAPSHOTS:
            result["figure"] = SNAPSHOTS[-1]
            result["source"] = "savefig"
            result["saved_file"] = SAVED[-1] if SAVED else None
        else:
            live = [f for f in FIGURES if f.get_axes()]
            if live:
                result["figure"] = figure_facts(live[-1])
                result["source"] = "open figure"
                _orig_savefig(live[-1], "_harness_chart.png", dpi=100)
                result["saved_file"] = "_harness_chart.png"
        fig = result["figure"]
        result["ok"] = bool(fig and any(a["series"] for a in fig["axes"]))
        if not result["ok"] and not result["error"]:
            result["error"] = "The script ran but left no matplotlib figure with plotted data."
    except Exception:
        result["error"] = traceback.format_exc(limit=3)[-1500:]
    with open(out_path, "w") as f:
        json.dump(result, f)


if __name__ == "__main__":
    main()
