---
description: Filter and definition phrasings the writer understands, mined from its training data. Copy the style.
---
# Filter phrasings

## Periods
- `Date from 2019-01-01 to 2019-12-31` (any range, fixed dates)
- `Fiscal year = FY2019` (only in domains with a fiscal calendar)
- `Calendar year = 2012`, `Month = 2012-03` (only in domains with calendar columns)
- Two periods: `Earlier period = FY2018`, `Later period = FY2019`; or `Current = 2018-10-01 to 2018-10-31`, `Previous = 2018-09-01 to 2018-09-30`
- Anchors: `As of 2020-06-15`

## Members
- `<column description> = <value>` with the exact value spelling from the schema or `find_values`: `Product category = Bikes`, `Country = Canada`, `Sales channel = Reseller`.
- `Exclude CustomerKey -1` where the domain has placeholder members (see the domain quirks).

## Lists and ranking
- `Top 10` / `Bottom 5`; add a tie rule when ties matter: `Top 10, ties by CustomerKey ascending`.
- `Share of total = value divided by the total of all rows`.

## Definitions (state them in words)
- `Active = at least one order in that month`
- `Retained = active in the month and in the following month`
- `Lapsed = ordered in the base period but not in the later period`
- `Daily Run Rate = total sales divided by 30` (state the window)
- `Sales per customer = total sales divided by distinct customers`
- `Margin = Sales Amount minus Total Product Cost` (use the domain's own column names)
