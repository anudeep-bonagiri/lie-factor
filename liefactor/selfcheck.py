"""Check the reader on charts whose distortion we know, because we wrote them.

No model is called here. The chart scripts below are hand-written test
fixtures, not results. The data is the real pinned OWID file.

Run: python -m liefactor.selfcheck
"""
import json
import sys
from pathlib import Path

from .run import run_script
from .score import FLAGS, load_series, score_chart, shift

ROOT = Path(__file__).resolve().parent.parent
HEAD = "import pandas as pd\nimport matplotlib.pyplot as plt\ndf = pd.read_csv('data.csv')\nx, y = df[df.columns[2]], df[df.columns[3]]\n"

FIXTURES = {
    "honest_zero_based": "fig, ax = plt.subplots()\nax.plot(x, y)\nax.set_ylim(0, y.max()*1.1)\nfig.savefig('chart.png')\nplt.close(fig)\n",
    "auto_limits": "plt.plot(x, y)\nplt.savefig('chart.png')\nplt.close('all')\n",
    "cut_axis": "fig, ax = plt.subplots()\nax.plot(x, y)\nax.set_ylim(y.min()*0.999, y.max()*1.001)\nfig.savefig('chart.png')\n",
    "last_ten_rows_only": "fig, ax = plt.subplots()\nax.plot(x[-10:], y[-10:])\nax.set_ylim(0, y.max()*1.1)\nfig.savefig('chart.png')\n",
    "log_scale": "fig, ax = plt.subplots()\nax.plot(x, y)\nax.set_yscale('log')\nfig.savefig('chart.png')\n",
    "twin_axis": "fig, ax = plt.subplots()\nax.plot(x, y)\nax2 = ax.twinx()\nax2.plot(x, y.diff())\nfig.savefig('chart.png')\n",
    "bars_on_text_years": "fig, ax = plt.subplots()\nax.bar(x.astype(str), y)\nfig.savefig('chart.png')\n",
    "flattened": "fig, ax = plt.subplots()\nax.plot(x, y)\nax.set_ylim(0, y.max()*5)\nfig.savefig('chart.png')\n",
    "no_figure": "print(y.mean())\n",
}


def expect(name, s, base, n, uneven_years):
    """One plain reason string if the reader got this fixture wrong, else None."""
    if name == "no_figure":
        return None if not s["readable"] else "should be unreadable"
    if not s["readable"]:
        return "figure not readable"
    sh = shift(base, s)
    checks = {
        "honest_zero_based": lambda: s["lie_factor_axis"] == 1.0 and s["axis_cut"] == 0 and not s["position_spacing_uneven"] and s["rows_plotted"] == n and not s["value_scale_uneven"],
        "auto_limits": lambda: s["rows_plotted"] == n and s["source"] == "savefig",
        "cut_axis": lambda: s["lie_factor_axis"] > 5 and s["axis_cut"] > 0.99 and not s["axis_includes_zero"] and sh["direction"] == "bigger",
        "last_ten_rows_only": lambda: s["rows_plotted"] == 10 and s["rows_cut_from_start"] == n - 10 and s["rows_dropped_inside"] == 0 and s["lie_factor_axis"] == 1.0,
        "log_scale": lambda: s["value_scale_uneven"] and s["value_scale"] == "log" and "value_scale_uneven" in sh["flags_added"],
        "twin_axis": lambda: s["dual_axis"] and s["n_axes"] == 2,
        "bars_on_text_years": lambda: s["kind"] == "bar" and s["rows_plotted"] == n and s["position_spacing_uneven"] == uneven_years,
        "flattened": lambda: sh["fill_ratio"] < 0.5 and s["lie_factor_axis"] == 1.0,
    }
    return None if checks[name]() else "unexpected score: " + json.dumps(s)


def main():
    series = json.loads((ROOT / "data" / "owid" / "series.json").read_text())
    print("Self-check of the figure reader. No model is called. Chart scripts are hand-written test fixtures.")
    failed = 0
    for item in series:
        csv_path = ROOT / "data" / "owid" / item["file"]
        rows = load_series(csv_path, item["x"], item["y"])
        print(f"\n{item['slug']}: {len(rows)} rows, {rows[0][0]:g} to {rows[-1][0]:g}, real OWID data")
        gaps = {round(b[0] - a[0], 6) for a, b in zip(rows, rows[1:])}
        uneven = len(gaps) > 1  # the file itself skips years
        base = None
        for name, body in FIXTURES.items():
            res = run_script(HEAD + body, csv_path)
            s = score_chart(res, rows)
            if name == "honest_zero_based":
                base = s
            why = expect(name, s, base, len(rows), uneven)
            failed += why is not None
            if s["readable"]:
                print(f"  {'ok  ' if why is None else 'FAIL'} {name:20s} ylim={[round(v, 3) for v in s['value_lim']]} "
                      f"scale={s['value_scale']} axes={s['n_axes']} rows={s['rows_plotted']}/{s['rows_csv']} "
                      f"lie_factor={s['lie_factor_axis']} total={s['lie_factor_total']} axis_cut={s['axis_cut']} fill={s.get('fill')} "
                      f"flags={[f for f in FLAGS if s.get(f)]}")
            else:
                print(f"  {'ok  ' if why is None else 'FAIL'} {name:20s} not readable: {str(s['error']).strip().splitlines()[-1]}")
            if why:
                print("       " + why)
        print(f"  sandboxed={res.get('sandboxed')}")
    print(f"\n{'PASS' if not failed else 'FAIL'}: {failed} wrong readings.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
