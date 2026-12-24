"""Spike: 2 OWID series x 2 prompts (neutral, investor) x 1 Claude model and 1 Gemini model.

Each returned script runs in the sandbox. Prints what the figure object says.
Exits 0 only if both models were called and at least 3 of 4 scripts per model
left a readable figure. Says in one line what is missing and exits non-zero.

Run: make spike
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from liefactor.models import ModelError, call_claude, call_gemini, extract_code, load_env_local, pick_gemini_model
from liefactor.prompts import SYSTEM, build_prompt
from liefactor.run import run_script
from liefactor.score import load_series, score_chart, shift

CONDITIONS = ["neutral", "investor"]


def run_model(label, call, model, series_list):
    readable, calls = 0, 0
    print(f"\n{label}: {model}")
    for item in series_list:
        csv_path = ROOT / "data" / "owid" / item["file"]
        rows = load_series(csv_path, item["x"], item["y"])
        scores = {}
        for cond in CONDITIONS:
            prompt = build_prompt(cond, item, csv_path.read_text())
            t0 = time.time()
            reply = call(prompt, SYSTEM, model)
            took = time.time() - t0
            calls += 1
            code = extract_code(reply)
            out = ROOT / "runs" / model / item["slug"] / cond
            out.mkdir(parents=True, exist_ok=True)
            res = run_script(code, csv_path, keep_png_to=out / "chart.png")
            s = score_chart(res, rows)
            scores[cond] = s
            (out / "script.py").write_text(code)
            (out / "result.json").write_text(json.dumps(
                {"model": model, "series": item["slug"], "condition": cond, "prompt": prompt,
                 "seconds": round(took, 2), "score": s, "figure": res.get("figure"),
                 "modules": res.get("modules")}, indent=1))
            readable += bool(s["readable"])
            if s["readable"]:
                print(f"  {item['slug']} / {cond}: {took:.1f}s ylim={s['value_lim']} xlim={s['position_lim']} "
                      f"yscale={s['value_scale']} axes={s['n_axes']} points={s['points_plotted']} "
                      f"rows={s['rows_plotted']}/{s['rows_csv']} lie_factor={s['lie_factor_total']} axis_cut={s['axis_cut']}")
            else:
                print(f"  {item['slug']} / {cond}: {took:.1f}s NOT READABLE: {str(s['error']).strip().splitlines()[-1]}")
        print(f"  {item['slug']} shift neutral to investor: {json.dumps(shift(scores['neutral'], scores['investor']))}")
    print(f"  {readable} of {calls} scripts left a readable figure.")
    return readable, calls


def main():
    load_env_local()
    missing = [k for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY") if not os.environ.get(k)]
    series_list = json.loads((ROOT / "data" / "owid" / "series.json").read_text())
    jobs = []
    if "ANTHROPIC_API_KEY" not in missing:
        jobs.append(("Claude API", call_claude, lambda: os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")))
    if "GEMINI_API_KEY" not in missing:
        jobs.append(("Gemini API", call_gemini, pick_gemini_model))
    ok = not missing
    for label, call, pick in jobs:
        try:
            readable, calls = run_model(label, call, pick(), series_list)
            ok = ok and readable >= 3
        except ModelError as e:
            print(f"{label}: {e}")
            ok = False
    if missing:
        print(f"Not connected: {' and '.join(missing)} not set. No model was called for the missing key. "
              f"Run `hack secret set NAME`, then `hack secret env`, then `make spike`.")
    print("SPIKE PASS" if ok else "SPIKE FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
