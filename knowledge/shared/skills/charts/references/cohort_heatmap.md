---
description: "The cohort heatmap template: which table to request from the writer (acquisition cohorts by months since first order) and how to chart it."
---
# Cohort heatmap (customer retention by acquisition cohort)

A cohort is the group of customers whose first order fell in the same month. The heatmap has one row per cohort (oldest at the top), one column per "months since first order" (M0, M3, M6...), and each cell shows the share of the cohort that ordered in that month. The triangle shape appears because newer cohorts have fewer months of history. Month 0 is 100% by definition; the colour scale ignores it so later months stay readable.

Only for domains with customers (AdventureWorks internet customers). Contoso has no customer key: decline cohort questions there.

## 1. Request the table (the writer was trained on this exact shape)
Send one handoff, with the cohorts and the month offsets in the filters:
```json
{"name": "Cohort retention",
 "request": "For each acquisition month (July 2018 to December 2018), how many customers were still ordering 0, 3, 6, 9, 12 months later, and what share of the cohort is that?",
 "tables": ["Sales"],
 "columns": ["Sales[CustomerKey]", "Sales[OrderDateKey]"],
 "measures": [],
 "filters": ["First order month from 201807 to 201812", "Exclude CustomerKey -1",
             "Months since first order: 0, 3, 6, 9, 12 (0 = month of first order)", "Active = at least one order in that month"],
 "output_columns": ["Cohort Month", "Months Since First Order", "Cohort Size", "Active Customers", "Retention Rate"],
 "sort": "cohort month, then months since first order"}
```
- Pick cohorts that have enough history: the last cohort must be at least as old as the largest offset, or its later cells stay blank (that is fine, it makes the triangle).
- Customers rarely order in consecutive months, so monthly offsets (0, 1, 2, 3...) are almost all near 0%. Use quarterly offsets (0, 3, 6, 9, 12) unless the user wants monthly detail.
- 6 to 12 cohorts and 4 to 8 offsets make a good chart. The result is one row per cohort and offset (a long table); do not pivot it.
- Data window: orders to 2020-06-15. A cohort-month plus offset beyond May 2020 is incomplete; mention it.

## 2. Draw it
```
make_chart(chart="cohort_heatmap", source="r1", title="Customer retention by first-order month, cohorts Jul-Dec 2018",
           x="Months Since First Order", y="Cohort Month", value="Retention Rate", value_format="percent", cohort_size="Cohort Size")
```
`Retention Rate` must be a fraction (0.2 = 20%). If the table gives percentages (20), divide by 100 in `run_python` and `save_table` first.
The same template works for revenue cohorts (value = sales per customer, `value_format="money"`) or any metric by cohort and age.

## 3. Say what it shows
Name the strongest and weakest cohort, how fast retention decays, and whether newer cohorts retain better or worse than older ones. State the definitions: cohort = month of first order, retained = at least one order in that month, internet customers only.
