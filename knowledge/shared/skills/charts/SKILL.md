---
description: When and how to draw charts (bar, line, area, scatter, pie, heatmap, cohort heatmap) from retrieved data with make_chart. Read before charting.
---
# Charts

You draw charts with `make_chart` from a table you have actually retrieved (`r1`, `r2`, ...) or derived and saved with `save_table`. A chart shows data, it never replaces it: only plot what the queries returned, never estimates.

## When to chart
- The user asks for a plot, chart, graph, heatmap, visual, trend line or "show me": always chart.
- You may chart without being asked when it is clearly clearer than a table: a time series with 4 or more points, a comparison across 3 or more categories, a share of total, a cohort table. Do not chart a single number or two values.
- Charts are in addition to your written answer: say what the chart shows (the high point, the trend, the outlier), do not repeat its numbers in a table.

## Choosing the type
| Question | Chart |
|---|---|
| Compare categories (sales by country, top 10 products) | `bar` (use `horizontal` for long names), sorted from largest to smallest |
| Change over time (monthly sales, a trend) | `line`; several groups: set `series` |
| Parts of a whole over time | `stacked_bar` or `area` |
| Share of a total with at most 6 to 8 parts | `pie` (otherwise a bar of shares) |
| Relationship between two numeric measures (price vs units) | `scatter` |
| A grid of two categories with one value (country x month, category x channel) | `heatmap` |
| Customer retention or revenue by acquisition cohort over time | `cohort_heatmap` (see `references/cohort_heatmap.md`) |

## Rules
1. **Only complete data.** A table that hit the row limit is refused. Partial periods (June 2020 in AdventureWorks) must be mentioned in the title or the answer.
2. **Title says what and when**: "Sales by channel, 2013", not "Chart". Axis titles when the column name is not obvious. Percent columns must hold fractions (0.25) with `value_format="percent"`; money columns use `money`.
3. **Keep it readable**: at most about 20 categories on a bar (keep the top N and group the rest into "Other" in Python first), at most 8 series on a line, one message per chart.
4. **Time goes left to right in order.** Query or sort the table chronologically before charting. Month keys such as 201807 are shown as 2018-07 automatically.
5. **Shape the table first when needed**: if the data is not one row per point, compute the table in `run_python`, `save_table("name", columns, rows)`, then chart `source="name"`.
6. One chart per `make_chart` call. Draw two charts when two views answer the question (for example a heatmap and a line of average retention).

## Workflow
Query (one clean grain) -> check against the control totals -> optional reshape in Python -> `make_chart` -> answer in words, with the definitions and the data window.
