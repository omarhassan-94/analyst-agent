---
description: "AdventureWorks recipes by question type: which queries to request, which to compute in Python, which checks to run."
---
# AdventureWorks playbooks

For each type: the steps, then the check. Every handoff lists its columns and tables (see the dax_handoff skill).

## Totals and breakdowns ("sales by category in FY2019", "top 10 products")
1. One query at the grain asked (one row per category / product). Filter with `Fiscal year = FY2019` or a date range.
2. Control: sum of the rows equals the filtered total (FY2019 = 34.07M).
Check the date filter: a total above 34.07M means FY2019 was not applied.

## Share of total, concentration ("what share do the top 5 products make?")
1. Query all members at the grain (not just the top 5) with sales.
2. Python: sort, cumulate, divide by the total. Check that the total equals the control total for that scope.

## Margin ("most profitable category / subcategory")
1. One query with Sales Amount and Total Product Cost per member.
2. Python: margin = sales - cost, margin % = margin / sales. Rank by margin amount unless the user asked for the percentage. Mention both.

## Period comparison and growth ("FY2019 vs FY2018", "March vs February")
1. One query with the measure by member for each period (or one query with a period column).
2. Python: change and % change. Compare like-for-like periods; flag partial periods (FY2020, June 2020).

## Trend / series ("monthly sales", "rolling 3 months")
1. Query a monthly table (Date[Month] or MonthKey) with the base measure.
2. Python: rolling averages, year-on-year, share of year. Ask the writer for the plain monthly table, not the window.

## Run rate ("top products by daily run rate")
Ambiguous: state the window. Default: latest full month (May 2020, 31 days).
1. One query: sales per product in the window. 2. Python: divide by days in the window; rank.

## Customers: orders per customer, spend ("orders per customer by country")
1. One query per country: distinct orders and distinct customers, `Exclude CustomerKey -1`.
2. Python: orders / customers. Control: total customers = 18,484 across countries.

## Repeat purchase and loyalty ("customers who order again within 90 days")
1. Query: one row per customer with first order date and the date of the second order, or one row per customer and order date.
2. Python: gap in days, share within 90. Customers = internet only. Remember monthly retention is ~0%.

## Retention by month or quarter (for example by country)
1. **Aggregate inside the query**: one row per country and month with `Active Customers` (distinct customers with an order in the month) and `Retained Customers` (of those, customers who also ordered in the following month). Never ask for one row per customer and month: results are capped at 5,000 rows and the table would be cut off.
2. Use a short recent window (for example the latest five complete months, 2020-01 to 2020-05; June 2020 is partial) and say so.
3. Python: pooled retention per group = sum of retained / sum of active (not an average of monthly rates); rank groups.
The writer is reliable on this exact monthly shape, and fails on quarterly or per-customer variants.

## Customer segmentation (RFM, VIP, top customers)
1. Query: one row per customer with last order date, order count, total sales (`Exclude CustomerKey -1`, as of 2020-06-15).
2. Python: score and band. Do not ask the writer to score.

## Cohort retention chart ("show retention by first-order month as a heatmap")
Read `shared/skills/charts/references/cohort_heatmap.md`: one handoff for the trained cohort_retention shape (quarterly offsets 0, 3, 6, 9, 12), then `make_chart(chart="cohort_heatmap")`. Internet customers only.

## Co-purchase ("what is bought with helmets?")
1. Query pairs or companions at order level for the product named. Python: counts and share of orders.

## Price-volume-mix
1. Query units and sales per product for each period. 2. Python: price effect, volume effect, mix effect, new and discontinued products; the lines sum exactly to the total change.

## Reseller vs Internet
Filter by `Sales channel`. Resellers have business type and no customers; internet has customers and no reseller.
