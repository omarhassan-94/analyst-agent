"""Chart templates: turns a retrieved table plus a small spec into a Plotly figure (plain dicts, no plotly package needed).

Templates: bar, stacked_bar, line, area, scatter, pie, heatmap and cohort_heatmap (acquisition cohorts by months since first order).
Only data that was actually retrieved is plotted: the caller passes a result table, and truncated results are refused."""
from __future__ import annotations

import datetime
import re

PALETTE = ["#2f6fdb", "#e07b39", "#2a9d8f", "#8a63d2", "#d6457c", "#8b949e", "#c9a227", "#3c9ae8", "#5b8c3a", "#a05a2c"]
CHARTS = ("bar", "stacked_bar", "line", "area", "scatter", "pie", "heatmap", "cohort_heatmap")
MAX_POINTS = 1500
FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif'


class ChartError(ValueError):
    """The spec cannot be drawn from this table. The message tells the analyst what to change."""


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def label(v):
    """Readable axis labels: 201807 -> 2018-07, 20190315 -> 2019-03-15, '7/1/2017 12:00:00 AM' -> 2017-07-01."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, int):
        if 190001 <= v <= 209912 and 1 <= v % 100 <= 12:
            return f"{v // 100}-{v % 100:02d}"
        if 19000101 <= v <= 20991231 and 1 <= (v // 100) % 100 <= 12 and 1 <= v % 100 <= 31:
            return f"{v // 10000}-{(v // 100) % 100:02d}-{v % 100:02d}"
        return v
    if isinstance(v, str):
        if v.isdigit() and len(v) in (6, 8):      # a month or date key that arrived as text
            shown = label(int(v))
            if shown != int(v):
                return shown
        for fmt in ("%m/%d/%Y %I:%M:%S %p", "%Y-%m-%dT%H:%M:%S"):
            try:
                d = datetime.datetime.strptime(v, fmt)
                return d.strftime("%Y-%m-%d") if (d.hour, d.minute) == (0, 0) else d.strftime("%Y-%m-%d %H:%M")
            except ValueError:
                pass
    return v


def _fmt(v, kind):
    if v is None:
        return ""
    if kind == "percent":
        return f"{v * 100:.0f}%" if abs(v) >= 0.095 or v == 0 else f"{v * 100:.1f}%"
    if kind == "money":
        a = abs(v)
        for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if a >= div:
                return f"${v / div:,.3g}{suf}"
        return f"${v:,.0f}"
    if isinstance(v, float) and not v.is_integer():
        return f"{v:,.2f}"
    return f"{int(v):,}"


def _nice_ticks(vmax):
    """About five round tick values from 0 to just past vmax, labelled $500K / $1.5M / $2B (d3's SI format would print G for billions)."""
    import math
    raw = vmax / 5
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    vals, v = [], 0.0
    while v < vmax:
        vals.append(v)
        v += step
    vals.append(v)
    def compact(x):
        a = abs(x)
        for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if a >= div:
                return f"${x / div:g}{suf}"
        return f"${x:g}"
    return vals, [compact(x) for x in vals]


def _tick(kind):
    return {"percent": ".0%", "money": "$,.3s"}.get(kind, ",")


def _col(table, name, what):
    cols = table["columns"]
    if name in cols:
        return cols.index(name)
    low = {c.lower(): i for i, c in enumerate(cols)}
    if name and name.lower() in low:
        return low[name.lower()]
    raise ChartError(f"{what} column '{name}' is not in the table. Columns are: {cols}")


def _layout(spec, table_rows_for_height=None):
    lay = {
        "title": {"text": spec.title, "x": 0, "xref": "container", "xanchor": "left", "y": 0.97, "yref": "container", "yanchor": "top",
                  "pad": {"l": 16, "t": 4}, "font": {"size": 16}},
        "font": {"family": FONT, "size": 13, "color": "#1f2328"},
        "paper_bgcolor": "#ffffff", "plot_bgcolor": "#ffffff",
        "margin": {"l": 64, "r": 24, "t": 64, "b": 56},
        "colorway": PALETTE, "hoverlabel": {"font": {"family": FONT}},
        "xaxis": {"title": {"text": spec.x_title or ""}, "gridcolor": "#eaeef2", "zeroline": False, "automargin": True},
        "yaxis": {"title": {"text": spec.y_title or ""}, "gridcolor": "#eaeef2", "zeroline": False, "automargin": True},
        "legend": {"orientation": "h", "y": -0.2},
        "height": 420,
    }
    return lay


def _series_groups(rows, xi, yi, si):
    """[(series name, [(x, y), ...])] keeping the order of first appearance."""
    groups = {}
    for r in rows:
        groups.setdefault(r[si] if si is not None else None, []).append((r[xi], r[yi]))
    return list(groups.items())


def build(spec, table):
    """spec: object with chart, title, x, y, value, series, x_title, y_title, value_format, cohort_size, horizontal, show_values.
    table: {"columns": [...], "rows": [[...]]}. Returns (figure, summary text)."""
    if spec.chart not in CHARTS:
        raise ChartError(f"chart must be one of {list(CHARTS)}")
    rows = table["rows"]
    if rows and [str(c) for c in rows[0]] == [str(c) for c in table["columns"]]:
        rows = rows[1:]                      # a repeated header row is not data
        table = {"columns": table["columns"], "rows": rows}
    if not rows:
        raise ChartError("the table has no rows")
    if len(rows) > MAX_POINTS:
        raise ChartError(f"{len(rows)} rows is too many to draw. Aggregate to a coarser grain or keep the top N first.")
    if spec.chart in ("heatmap", "cohort_heatmap"):
        return _heatmap(spec, table)
    xi, yi = _col(table, spec.x, "x"), _col(table, spec.y, "y")
    si = _col(table, spec.series, "series") if spec.series else None
    bad = [r[yi] for r in rows if r[yi] is not None and not _num(r[yi])]
    if bad:
        raise ChartError(f"y column '{spec.y}' must be numeric, found {bad[0]!r}")
    fmt = spec.value_format
    lay = _layout(spec)
    lay["yaxis"]["tickformat"] = _tick(fmt)
    data = []
    if spec.chart == "pie":
        if len(rows) > 12:
            raise ChartError("a pie chart needs at most 12 slices: group the small ones into 'Other' first, or use a bar chart")
        data = [{"type": "pie", "labels": [label(r[xi]) for r in rows], "values": [r[yi] for r in rows], "hole": 0.45, "sort": False,
                 "textinfo": "label+percent", "marker": {"colors": PALETTE}, "hovertemplate": "%{label}: %{value:,.2f}<extra></extra>"}]
        lay.pop("xaxis"); lay.pop("yaxis"); lay["showlegend"] = False
        return {"data": data, "layout": lay}, f"pie of {len(rows)} slices"
    groups = _series_groups(rows, xi, yi, si)
    if spec.chart in ("bar", "stacked_bar"):
        cats = len({label(r[xi]) for r in rows})
        if cats > 40:
            raise ChartError(f"{cats} categories is too many for a bar chart: keep the top 15 to 20 and group the rest, or use a line chart for a time series")
        for name, pts in groups:
            t = {"type": "bar", "name": str(name) if name is not None else spec.y, "x": [label(a) for a, _ in pts], "y": [b for _, b in pts],
                 "hovertemplate": "%{x}: %{y:,.2f}<extra>%{fullData.name}</extra>"}
            if spec.show_values and cats <= 15 and spec.chart == "bar":
                t["text"] = [_fmt(b, fmt) for _, b in pts]; t["textposition"] = "outside"; t["cliponaxis"] = False
            if spec.horizontal:
                t["orientation"] = "h"; t["x"], t["y"] = t["y"], t["x"]
            data.append(t)
        lay["xaxis"]["type"] = "category"      # month labels like 2013-01 must not be guessed as dates (every other label would vanish)
        if spec.chart == "stacked_bar":
            lay["barmode"] = "stack"
        elif si is not None:
            lay["barmode"] = "group"
        if spec.horizontal:
            lay["xaxis"], lay["yaxis"] = lay["yaxis"], lay["xaxis"]
            lay["yaxis"]["autorange"] = "reversed"; lay["yaxis"]["tickformat"] = ""
            lay["height"] = max(320, 34 * cats + 140)
        lay["showlegend"] = si is not None
        if si is None:
            lay["legend"] = {"visible": False}
        _money_axis(lay, rows, xi, yi, fmt, spec.horizontal, stacked=spec.chart == "stacked_bar")
    elif spec.chart in ("line", "area"):
        for name, pts in groups:
            t = {"type": "scatter", "mode": "lines+markers" if len(pts) <= 40 else "lines", "name": str(name) if name is not None else spec.y,
                 "x": [label(a) for a, _ in pts], "y": [b for _, b in pts], "line": {"width": 2.5},
                 "hovertemplate": "%{x}: %{y:,.2f}<extra>%{fullData.name}</extra>"}
            if spec.chart == "area":
                t["fill"] = "tonexty" if data else "tozeroy"; t["stackgroup"] = "one"
            data.append(t)
        lay["xaxis"]["type"] = "category" if any(isinstance(label(r[xi]), str) for r in rows) else "linear"
        lay["showlegend"] = si is not None
        _money_axis(lay, rows, xi, yi, fmt, False, stacked=spec.chart == "area")
    else:  # scatter
        if any(not _num(r[xi]) for r in rows):
            raise ChartError(f"x column '{spec.x}' must be numeric for a scatter plot")
        for name, pts in groups:
            data.append({"type": "scatter", "mode": "markers", "name": str(name) if name is not None else spec.y, "x": [a for a, _ in pts], "y": [b for _, b in pts],
                         "marker": {"size": 9, "opacity": 0.75}})
        lay["showlegend"] = si is not None
    return {"data": data, "layout": lay}, f"{spec.chart} with {sum(len(p) for _, p in groups)} points" + (f" in {len(groups)} series" if si is not None else "")


def _money_axis(lay, rows, xi, yi, fmt, horizontal, stacked):
    vals = [r[yi] for r in rows if _num(r[yi])]
    if fmt != "money" or not vals or min(vals) < 0 or max(vals) <= 0:
        return
    if stacked:
        tot = {}
        for r in rows:
            if _num(r[yi]):
                tot[r[xi]] = tot.get(r[xi], 0) + r[yi]
        vmax = max(tot.values())
    else:
        vmax = max(vals)
    tv, tt = _nice_ticks(vmax)
    ax = lay["xaxis"] if horizontal else lay["yaxis"]
    ax.update({"tickvals": tv, "ticktext": tt, "tickformat": "", "range": [0, tv[-1]]})


def _heatmap(spec, table):
    cohort = spec.chart == "cohort_heatmap"
    xi, yi = _col(table, spec.x, "x"), _col(table, spec.y, "y")
    vi = _col(table, spec.value, "value") if spec.value else None
    if vi is None:
        raise ChartError("a heatmap needs 'value': the column holding the number shown in each cell")
    si = _col(table, spec.cohort_size, "cohort_size") if (cohort and spec.cohort_size) else None
    rows = table["rows"]
    bad = [r[vi] for r in rows if r[vi] is not None and not _num(r[vi])]
    if bad:
        raise ChartError(f"value column '{spec.value}' must be numeric, found {bad[0]!r}")
    xs = sorted({r[xi] for r in rows}, key=lambda v: (not _num(v), v if _num(v) else str(v)))
    ys = list(dict.fromkeys(r[yi] for r in rows))
    if cohort:
        ys = sorted(ys, key=lambda v: str(v))   # oldest cohort first (row labels sort as yyyymm / yyyy-mm)
    if len(xs) > 40 or len(ys) > 60:
        raise ChartError(f"{len(ys)} rows x {len(xs)} columns is too large for a heatmap: use fewer cohorts or fewer periods")
    cell = {(r[yi], r[xi]): r[vi] for r in rows}
    fmt = spec.value_format
    z = [[cell.get((y, x)) for x in xs] for y in ys]
    text = [[_fmt(v, fmt) if spec.show_values else "" for v in row] for row in z]
    sizes = {}
    if si is not None:
        for r in rows:
            sizes.setdefault(r[yi], r[si])
    ylabels = [f"{label(y)}  (n={_fmt(sizes[y], 'number')})" if y in sizes and sizes[y] is not None else str(label(y)) for y in ys]
    xlabels = [f"M{int(x)}" if (cohort and _num(x)) else str(label(x)) for x in xs]
    flat = [v for row in z for v in row if v is not None]
    lo = 0 if (flat and min(flat) >= 0) else None
    scale = [[0, "#f3f7fd"], [0.25, "#c5d9f7"], [0.5, "#7fa9ec"], [0.75, "#2f6fdb"], [1, "#12358a"]]
    t = {"type": "heatmap", "z": z, "x": xlabels, "y": ylabels, "text": text, "texttemplate": "%{text}", "colorscale": scale, "hoverongaps": False,
         "xgap": 2, "ygap": 2, "colorbar": {"tickformat": _tick(fmt), "thickness": 14, "outlinewidth": 0, "title": {"text": spec.value_title or ""}},
         "hovertemplate": ("Cohort %{y}<br>%{x} after first order<br>" if cohort else "%{y} / %{x}<br>") + "%{z:" + (".1%" if fmt == "percent" else ",.2f") + "}<extra></extra>"}
    if lo is not None:
        t["zmin"] = lo
    if cohort:   # month 0 is 100% by definition: keep it out of the colour scale so the later months stay readable
        later = [v for r in rows if _num(r[xi]) and r[xi] != 0 and r[vi] is not None for v in [r[vi]]]
        if later and max(later) > 0:
            t["zmax"] = max(later)
        t["colorbar"]["title"] = {"text": spec.value_title or "Retention (colour scale excludes M0)"}
    lay = _layout(spec)
    lay["xaxis"] = {"title": {"text": spec.x_title or ("Months since first order" if cohort else "")}, "side": "top" if cohort else "bottom", "automargin": True, "type": "category", "showgrid": False}
    lay["yaxis"] = {"title": {"text": spec.y_title or ("Acquisition cohort" if cohort else "")}, "autorange": "reversed", "automargin": True, "type": "category", "showgrid": False}
    lay["height"] = int(min(900, max(340, 34 * len(ys) + 150)))
    lay["margin"] = {"l": 150, "r": 24, "t": 130 if cohort else 64, "b": 40}
    lay["legend"] = {"visible": False}
    return {"data": [t], "layout": lay}, f"{'cohort ' if cohort else ''}heatmap {len(ys)} rows x {len(xs)} columns, {len(flat)} filled cells"
