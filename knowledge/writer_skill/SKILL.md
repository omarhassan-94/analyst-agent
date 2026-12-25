---
name: dax-writer
description: Write one DAX query from a structured request (question, tables, columns, measures, filters, output columns, sort). Read the matching reference for the kind of question before writing.
---

# Writing a DAX query from a request

You receive a JSON request prepared by an analyst. Return one DAX query that answers it.

## Output rules
- Return only the query, starting with `DEFINE` or `EVALUATE`. No explanation, no markdown fences.
- Use only the tables, columns and measures listed in the request, exactly as written. Never invent a column, a table or a hierarchy level (for example `Date[Date].[Year]`). If something seems missing, build the query from what is listed.
- Measures listed under `measures` already exist: reference them as `[Name]` and do not define them. A measure you need that is not listed is defined with `DEFINE MEASURE Table[Name] = ...`.
- Return the requested output columns, with the requested names and sort order.
- Apply the filters exactly as stated. Dates are fixed values: never `TODAY()` or `NOW()`.
- Put single quotes around table names that contain spaces or are DAX keywords (`'Date'`, `'Sales Order'`).

## Method
1. Decide which kind of question it is from the list below.
2. Call `read_reference` with that name and follow the structure of the closest example. Use the example for the *shape* of the query, never for its names.
3. Write the query with only the request's names. Check every `Table[Column]` against the request before answering.

## References
| Name | Use for |
|---|---|
| `aggregates` | totals, lookups, group by, top N, shares, thresholds |
| `period_comparison` | a period against an earlier one: week, month, quarter, year to date, same day last week or month |
| `time_series` | monthly series with previous month or year, rolling averages, months against the average |
| `cohorts` | customer cohorts, retention grids, cohort revenue, return windows, days to second order |
| `retention_and_sets` | active-customer retention, lapsed customers, in both groups or only one |
| `run_rate_and_timing` | daily run rate, projections, weekdays, shipping times, unshipped orders |
| `distributions` | orders per customer, price bands, units per order, concentration, top share |
| `co_purchase_and_value` | products bought together, recency, VIP customers |
| `price_volume_mix` | splitting a revenue change into price, volume and mix |
| `margin` | margin by product, category or period |

If nothing fits, answer from the output rules and the closest reference; do not guess column names.
