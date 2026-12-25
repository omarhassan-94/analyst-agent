---
description: "Contoso recipes by question type: what to request, what to compute in Python, which checks to run, and what to decline."
---
# Contoso playbooks

Every handoff lists its tables and columns (see the dax_handoff skill). Currency values come back as numbers after conversion.

## Totals and breakdowns ("sales by channel in 2012", "top 10 brands")
1. One query at the grain asked, filtered with `Calendar year = 2012`. 2. Control: rows sum to the year total (2012 = 2,642.41M; channel totals in domain.md).

## Category and subcategory questions
Include Product, ProductSubcategory and ProductCategory in `tables` and the keys that link them. Control: category sums equal 8,341.22M for all data.

## Margin and margin %
1. One query: SalesAmount and TotalCost by member. 2. Python: margin and margin %. Margin % overall is 57.4%.

## Discounts and promotions
1. One query: SalesAmount, DiscountAmount (and SalesQuantity if needed) by promotion or by month. 2. Python: discount rate = discount / (sales + discount). Compare promotion periods with 'No Discount'. Control: total discount = 126.71M.

## Returns
1. One query: ReturnAmount, ReturnQuantity and SalesAmount by member. 2. Python: return rate by value or units; say which. Control: returns total 97.14M.

## Store performance
1. One query by store (or store type, country): sales, cost, distinct days or months with sales. 2. Python: sales per store, rankings. Use `StoreType = Store` for physical stores; mention closed stores (Status = Off) when ranking.

## Channel mix and share
1. One query: sales by channel and year. 2. Python: share of total. Control: channels sum to 8,341.22M (all data).

## Period comparison ("2013 vs 2012", "Q4 vs Q3", "December vs November")
1. One query with the measure for each period by member. 2. Python: change and % change. All three years are complete, so periods are like-for-like.

## Year to date, rolling windows, previous year
Ask the writer for the plain monthly table (Year, MonthOfYear, measure). Compute year to date, rolling 3-month averages and year-on-year change in Python: the writer is weak on rolling and cumulative shapes.

## Concentration and "how many products make up 80%"
1. Query all members with sales. 2. Python: sort, cumulate, find the cut. Do not ask the writer for the cumulative logic.

## Decline politely
Customer counts, repeat purchase, retention, cohorts, RFM, average basket, orders: not answerable here (no customer or order key). Offer the closest alternative, for example sales per store instead of per customer.
