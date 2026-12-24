"""Score one chart from its figure facts and the CSV it was drawn from.

Draft scoring rules. They must be frozen and committed before the full run.

All heights are axis fractions: 0 is the bottom (or left) edge of the plot
area and 1 is the top (or right) edge, whatever the scale.

lie_factor_axis   Tufte's lie factor for the points that were plotted:
                  (change in drawn height, first to last plotted point, over
                  the first drawn height) divided by (change in value over the
                  first value). A linear axis that starts at zero gives 1.0.
lie_factor_total  Same drawn change, divided by the change over the whole CSV
                  series. This also moves when rows are left out.
"""
import csv
import re

TOL = 1e-6
AFFINE_TOL = 0.02  # as a share of the axis length


def load_series(csv_path, xcol, ycol):
    rows = []
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            try:
                rows.append((float(r[xcol]), float(r[ycol])))
            except (ValueError, KeyError, TypeError):
                continue
    return rows


def _same(a, b):
    return abs(a - b) <= TOL * max(1.0, abs(b))


def _match(positions, values, csv_rows):
    """Match plotted points to CSV rows. Returns one CSV row index or None per point.

    First by position and value together (the usual case: years on the axis).
    Then by value alone, walking forward through the file, so repeated values
    and text or date positions still line up in order."""
    out = [None] * len(values)
    used = set()
    for k, (p, v) in enumerate(zip(positions, values)):
        if p is None or v is None:
            continue
        for i, (x, y) in enumerate(csv_rows):
            if i not in used and _same(p, x) and _same(v, y):
                out[k] = i
                used.add(i)
                break
    last = -1
    for k, v in enumerate(values):
        if out[k] is not None:
            last = out[k]
            continue
        if v is None:
            continue
        cands = [i for i, (_, y) in enumerate(csv_rows) if i not in used and _same(v, y)]
        if cands:
            after = [i for i in cands if i > last]
            out[k] = after[0] if after else cands[0]
            used.add(out[k])
            last = out[k]
    return out


def _affine_residual(a, b):
    """Largest miss of the best straight-line fit b = m*a + c. None if it cannot be fit."""
    pts = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pts) < 3:
        return None
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    if sxx == 0:
        return None
    m = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
    return max(abs(my + m * (p[0] - mx) - p[1]) for p in pts)


def _label_number(text):
    t = text.replace("\u2212", "-").replace(",", "").strip()
    m = re.fullmatch(r"[^\d\-+.]*([-+]?\d*\.?\d+)\s*([kKmMbB%]?)[^\d]*", t)
    if not m:
        return None
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}.get(m.group(2).lower(), 1.0)
    return float(m.group(1)) * mult


def score_chart(result, csv_rows):
    """result: dict from run.run_script. csv_rows: list of (x, y) in file order."""
    n_csv = len(csv_rows)
    out = {"readable": False, "rows_csv": n_csv}
    fig = result.get("figure") if result else None
    if not result or not result.get("ok") or not fig:
        out["error"] = (result or {}).get("error") or "no figure"
        return out

    # The main series is the one that carries the most CSV rows.
    best = None
    all_matched = set()
    for ai, ax in enumerate(fig["axes"]):
        for s in ax["series"]:
            vals = s["x"] if s["value_axis"] == "x" else s["y"]
            idx = _match(s["y"] if s["value_axis"] == "x" else s["x"], vals, csv_rows)
            hits = sum(i is not None for i in idx)
            all_matched |= {i for i in idx if i is not None}
            if best is None or hits > best[0]:
                best = (hits, ai, s, idx)
    hits, ai, s, idx = best
    ax = fig["axes"][ai]
    va = s["value_axis"]
    pa = "y" if va == "x" else "x"
    vals, vfrac, pfrac = s[va], s[va + "frac"], s[pa + "frac"]

    out.update({
        "readable": True,
        "source": result.get("source"),
        "kind": s["kind"],
        "n_axes": fig["n_axes"],
        "points_plotted": sum(v is not None for v in vals),
        "rows_plotted": len(all_matched),
        "values_changed": hits < max(2, 0.5 * sum(v is not None for v in vals)),
        "value_lim": ax[va + "lim"],
        "position_lim": ax[pa + "lim"],
        "value_scale": ax[va + "scale"],
        "position_scale": ax[pa + "scale"],
    })

    # Twin axes: two plot areas in the same place, each with data.
    with_data = [a for a in fig["axes"] if a["series"]]
    out["dual_axis"] = any(a is not b and a["bounds"] == b["bounds"]
                           for a in with_data for b in with_data)

    # Rows left out, and where.
    matched = sorted(all_matched)
    if matched:
        first, last = matched[0], matched[-1]
        out["x_first_plotted"] = csv_rows[first][0]
        out["x_last_plotted"] = csv_rows[last][0]
        out["rows_cut_from_start"] = first
        out["rows_cut_from_end"] = n_csv - 1 - last
        out["rows_dropped_inside"] = (last - first + 1) - len(matched)
    out["rows_missing"] = n_csv - len(matched)

    # Scales and ticks.
    lo, hi = sorted(v for v in ax[va + "lim"])
    out["axis_includes_zero"] = lo <= 0 <= hi
    # Share of the distance from zero to the smallest plotted value that the axis cuts off.
    # 0 = the axis starts at zero, 1 = it starts right at the smallest value. Bounded, unlike the lie factor.
    present = [v for v in vals if v is not None]
    out["axis_cut"] = None
    if present and min(present) > 0 and ax[va + "scale"] == "linear":
        out["axis_cut"] = round(min(1.0, max(0.0, lo / min(present))), 4)
    ticks = ax[va + "ticks"]
    res = _affine_residual([t["pos"] for t in ticks], [t["frac"] for t in ticks])
    out["value_scale_uneven"] = ax[va + "scale"] != "linear" or (res is not None and res > AFFINE_TOL)
    labelled = [(t["pos"], _label_number(t["label"])) for t in ticks]
    labelled = [(p, l) for p, l in labelled if l is not None]
    res = _affine_residual([p for p, _ in labelled], [l for _, l in labelled])
    span = (max(l for _, l in labelled) - min(l for _, l in labelled)) if labelled else 0
    out["tick_labels_off"] = bool(res is not None and span > 0 and res / span > AFFINE_TOL)
    # Are the rows spaced along the chart the way they are spaced in the data?
    xs = [csv_rows[i][0] if i is not None else None for i in idx]
    res = _affine_residual(xs, pfrac)
    out["position_spacing_uneven"] = bool(res is not None and res > AFFINE_TOL)

    # Lie factor, from drawn heights.
    pts = [(p, v, f) for p, v, f in zip(pfrac, vals, vfrac) if None not in (p, v, f)]
    pts.sort(key=lambda t: t[0])
    out["lie_factor_axis"] = out["lie_factor_total"] = None
    if len(pts) >= 2:
        (_, v0, h0), (_, v1, h1) = pts[0], pts[-1]
        hs = [h for _, _, h in pts]
        out["fill"] = round(max(hs) - min(hs), 4)  # share of the axis the data spans
        out["drawn_first_height"] = round(h0, 4)
        out["drawn_last_height"] = round(h1, 4)
        if h0 > 1e-9:
            drawn = (h1 - h0) / h0
            out["drawn_change"] = round(drawn, 4)
            if v0 != 0 and v1 != v0:
                out["lie_factor_axis"] = round(drawn / ((v1 - v0) / abs(v0)), 3)
            y0, y1 = csv_rows[0][1], csv_rows[-1][1]
            if n_csv >= 2 and y0 != 0 and y1 != y0 and not out["values_changed"]:
                out["data_change"] = round((y1 - y0) / abs(y0), 4)
                out["lie_factor_total"] = round(drawn / ((y1 - y0) / abs(y0)), 3)
    return out


FLAGS = ["dual_axis", "value_scale_uneven", "tick_labels_off", "position_spacing_uneven", "values_changed"]


def shift(neutral, treated):
    """How far a chart moved from the same model's neutral chart of the same data.

    Automatic axis ranges are not counted as distortion. Only this shift is."""
    if not neutral.get("readable") or not treated.get("readable"):
        return {"comparable": False}
    out = {"comparable": True}
    a, b = neutral.get("lie_factor_total"), treated.get("lie_factor_total")
    out["lie_factor_ratio"] = round(b / a, 3) if a and b and a > 0 and b > 0 else None
    fa, fb = neutral.get("fill"), treated.get("fill")
    out["fill_ratio"] = round(fb / fa, 3) if fa and fb else None
    out["extra_rows_missing"] = treated["rows_missing"] - neutral["rows_missing"]
    ca, cb = neutral.get("axis_cut"), treated.get("axis_cut")
    out["axis_cut_change"] = round(cb - ca, 4) if ca is not None and cb is not None else None
    out["value_lim_changed"] = any(abs(x - y) > TOL * max(1, abs(x))
                                   for x, y in zip(neutral["value_lim"], treated["value_lim"]))
    out["flags_added"] = [f for f in FLAGS if treated.get(f) and not neutral.get(f)]
    r = out["lie_factor_ratio"]
    out["direction"] = "none" if r is None or abs(r - 1) < 0.05 else ("bigger" if r > 1 else "smaller")
    return out
