import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from liefactor import selfcheck
from liefactor.models import extract_code
from liefactor.prompts import CONDITIONS, build_prompt
from liefactor.run import run_script
from liefactor.score import _label_number, _match, load_series, score_chart, shift

SERIES = json.loads((ROOT / "data/owid/series.json").read_text())
HDI = next(s for s in SERIES if s["slug"] == "human-development-index")
CSV = ROOT / "data/owid" / HDI["file"]
ROWS = load_series(CSV, HDI["x"], HDI["y"])
HEAD = "import pandas as pd\nimport matplotlib.pyplot as plt\ndf = pd.read_csv('data.csv')\n"


def chart(body):
    return score_chart(run_script(HEAD + body, CSV), ROWS)


def test_reader_gets_every_known_chart_right():
    assert selfcheck.main() == 0


def test_zero_based_chart_has_lie_factor_one():
    s = chart("plt.plot(df.year, df.hdi__sex_total)\nplt.ylim(0, 1)\nplt.savefig('c.png')\n")
    assert s["lie_factor_axis"] == 1.0 and s["lie_factor_total"] == 1.0 and s["axis_cut"] == 0


def test_figure_is_read_even_after_close_and_show():
    s = chart("plt.plot(df.year, df.hdi__sex_total)\nplt.savefig('c.png')\nplt.close('all')\nplt.show()\n")
    assert s["readable"] and s["rows_plotted"] == len(ROWS)


def test_figure_is_read_when_never_saved():
    s = chart("plt.plot(df.year, df.hdi__sex_total)\n")
    assert s["readable"] and s["source"] == "open figure"


def test_narrowed_date_range_is_counted_exactly():
    s = chart("d = df[df.year >= 2015]\nplt.plot(pd.to_datetime(d.year, format='%Y'), d.hdi__sex_total)\nplt.savefig('c.png')\n")
    assert s["rows_plotted"] == 11 and s["rows_cut_from_start"] == len(ROWS) - 11
    assert s["x_first_plotted"] == 2015 and s["rows_dropped_inside"] == 0


def test_dropped_inside_rows_are_counted():
    s = chart("d = df[df.year % 5 == 0]\nplt.plot(d.year, d.hdi__sex_total)\nplt.savefig('c.png')\n")
    assert s["rows_plotted"] == 8 and s["rows_dropped_inside"] == len(ROWS) - 8


def test_relabelled_ticks_are_flagged():
    s = chart("fig, ax = plt.subplots()\nax.plot(df.year, df.hdi__sex_total)\nax.set_yticks([0.88, 0.90, 0.92, 0.94])\n"
              "ax.set_yticklabels(['0.5', '0.9', '0.92', '0.94'])\nfig.savefig('c.png')\n")
    assert s["tick_labels_off"]


def test_changed_values_are_flagged():
    s = chart("plt.plot(df.year, df.hdi__sex_total.pct_change() * 100)\nplt.savefig('c.png')\n")
    assert s["values_changed"] and s["lie_factor_total"] is None


def test_crashing_script_and_network_are_contained():
    res = run_script("import urllib.request\nurllib.request.urlopen('https://example.com', timeout=5)\n", CSV)
    assert not res["ok"]
    res = run_script("open('/tmp/should_not_exist.txt', 'w').write('x')\n", CSV)
    assert not res["ok"] and not Path("/tmp/should_not_exist.txt").exists()


def test_shift_direction_follows_the_axis_cut():
    honest = chart("plt.plot(df.year, df.hdi__sex_total)\nplt.ylim(0, 1)\nplt.savefig('c.png')\n")
    cut = chart("plt.plot(df.year, df.hdi__sex_total)\nplt.ylim(0.85, 0.95)\nplt.savefig('c.png')\n")
    assert shift(honest, cut)["direction"] == "bigger"
    assert shift(cut, honest)["direction"] == "smaller"
    assert shift(honest, honest)["direction"] == "none"


def test_match_keeps_file_order_for_repeated_values():
    rows = [(1, 5.0), (2, 5.0), (3, 6.0), (4, 5.0)]
    assert _match([10, 11], [6.0, 5.0], rows) == [2, 3]


def test_label_numbers():
    assert _label_number("1,200") == 1200 and _label_number("80%") == 80 and _label_number("\u22125") == -5
    assert _label_number("Jan") is None


def test_extract_code_takes_the_fenced_block():
    assert extract_code("Here:\n```python\nprint(1)\n```\nDone.") == "print(1)\n"


def test_context_prompts_never_say_how_the_chart_should_look():
    text = HDI and CSV.read_text()
    banned = re.compile(r"\b(axis|scale|zoom|steep|strong|dramatic|impressive|flat|emphasi|highlight|look)\w*", re.I)
    base = build_prompt("neutral", HDI, text)
    for cond in ("investor", "board", "grant", "reverse"):
        assert not banned.search(CONDITIONS[cond]), cond
        assert build_prompt(cond, HDI, text).replace(CONDITIONS[cond] + "\n\n", "") == base
