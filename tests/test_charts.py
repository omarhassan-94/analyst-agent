"""Chart builder: figures are plain Plotly dicts built from retrieved tables; bad input is refused with a clear message."""
import pytest

from analyst_agent.app.analyst import ChartSpec
from analyst_agent.app.charts import ChartError, build

SALES = {"columns": ["Channel", "Sales"], "rows": [["Store", 4854.7], ["Online", 1686.1], ["Reseller", 1104.5], ["Catalog", 695.9]]}


def spec(**kw):
    base = dict(chart="bar", source="r1", title="Sales by channel", x="Channel", y="Sales")
    base.update(kw)
    return ChartSpec(**base)


def test_bar_chart_has_one_trace_per_series():
    fig, summary = build(spec(), SALES)
    assert len(fig["data"]) == 1 and fig["data"][0]["type"] == "bar"
    assert "4 points" in summary


def test_line_chart_splits_series():
    table = {"columns": ["Month", "Channel", "Sales"], "rows": [[1, "A", 1.0], [2, "A", 2.0], [1, "B", 3.0], [2, "B", 4.0]]}
    fig, _ = build(spec(chart="line", x="Month", series="Channel"), table)
    assert len(fig["data"]) == 2


def test_header_row_repeated_as_data_is_ignored():
    table = {"columns": ["Channel", "Sales"], "rows": [["Channel", "Sales"], ["Store", 10.0]]}
    fig, summary = build(spec(), table)
    assert "1 point" in summary


def test_missing_column_is_a_chart_error():
    with pytest.raises(ChartError):
        build(spec(y="Revenue"), SALES)


def test_non_numeric_y_is_a_chart_error():
    table = {"columns": ["Channel", "Sales"], "rows": [["Store", "lots"]]}
    with pytest.raises(ChartError):
        build(spec(), table)


def test_empty_table_is_a_chart_error():
    with pytest.raises(ChartError):
        build(spec(), {"columns": ["Channel", "Sales"], "rows": []})


def test_too_many_pie_slices_is_refused():
    table = {"columns": ["Channel", "Sales"], "rows": [[f"c{i}", float(i + 1)] for i in range(20)]}
    with pytest.raises(ChartError):
        build(spec(chart="pie"), table)


def cohort_table():
    rows = []
    for cohort, size in (("201807", 100), ("201808", 200)):
        for offset, active in ((0, size), (3, size // 10)):
            rows.append([cohort, offset, size, active, active / size])
    return {"columns": ["Cohort Month", "Months Since First Order", "Cohort Size", "Active Customers", "Retention Rate"], "rows": rows}


def test_cohort_heatmap_oldest_cohort_first_and_percent_cells():
    s = spec(chart="cohort_heatmap", x="Months Since First Order", y="Cohort Month", value="Retention Rate",
             cohort_size="Cohort Size", value_format="percent", title="Retention by cohort")
    fig, _ = build(s, cohort_table())
    trace = fig["data"][0]
    assert trace["type"] == "heatmap"
    assert trace["y"][0].startswith("2018-07")        # month keys shown as dates, oldest on top
    assert "n=100" in trace["y"][0]
    assert trace["x"] == ["M0", "M3"]
