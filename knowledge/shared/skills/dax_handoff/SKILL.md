---
description: "How to brief the DAX writer: the exact handoff format, how to phrase filters, and what the writer can and cannot do. Read before the first query_data call."
---
# Briefing the DAX writer

The writer is a small model fine-tuned on one request format. It receives your handoff as JSON and returns one DAX query. It does not see the conversation, the schema reference or your reasoning. Everything it needs must be in the handoff.

## Handoff fields (the `query_data` tool takes exactly these)
| Field | Content |
|---|---|
| `request` | One or two plain sentences: what this step asks for. |
| `tables` | Tables needed, with their exact model names. |
| `columns` | `Table[Column]` the query may use. Every column used by a filter or an output must be listed here, and its table in `tables`. Unused extras are fine. |
| `measures` | Saved measures that exist in the model. Usually empty; check the domain's schema.md. |
| `conditions` | **Every filter on a column goes here**, as `{column, op, values}`: `Calendar[Year] = 2012`, `Date[Date] between 2019-07-01 and 2020-06-30`, `Product[ProductCategory] = Bikes`. Write each value in the column's type (integer as 2012, DateTime as YYYY-MM-DD, text exactly as the schema lists it; use `find_values` when it does not). The system checks the column, the type, the value and the data's coverage before the writer sees it, and rewrites it into the writer's phrasing. A filter that selects nothing is refused: tell the user instead. |
| `filters` | Only what is not a column condition: `Top 10`, `Exclude CustomerKey -1`, definitions in words (phrasings in `references/filter_phrasings.md`). |

Periods: use the date columns listed in the active domain's "Date columns" section, never a column you have not seen there. If the period is the whole dataset, add no condition.
| `output_columns` | The result columns in order, with the exact names you want back. |
| `sort` | e.g. `Total Sales descending`, or null. |

Never include DAX, formulas or code. Define terms in words: `Active = at least one order in that month`.
All dates are fixed values: `Date from 2019-01-01 to 2019-12-31`. Never write "last year", "today" or "this month".

## What the writer does well (trained on these families)
Totals; totals by one or two dimensions; top and bottom N; shares of total; margin tables; rates (discount, return); period comparisons (month, quarter, year, previous period, previous year); running and rolling windows; year to date; customers by month (active, new, retained, lapsed, reactivated); repeat purchase and cohorts; co-purchase pairs and companions; recency and value segments; price-volume-mix on a clean two-period comparison. Details and limits: `references/writer_limits.md`.

## What the writer cannot be trusted with
Combinations it has not seen: lift, RFM scoring, ABC classes, quarterly retention, order gaps, longest gaps, order-size bands, reactivation windows, months above a standard deviation. Tested on unseen shapes it was right under 10 percent of the time. For these, decompose:
1. Ask for a plain grain table (one row per customer, product or month, with the base measures).
2. Do the scoring, banding, ranking and comparison in `run_python`.

## When a query fails
Read the error in the observation. Common causes: a column was not listed in `columns`, a name is misspelt, the filter wording is unfamiliar. Fix the handoff, not the thinking. Two failures on the same step: simplify, split into two queries, or use a coarser grain.
