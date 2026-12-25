---
description: "AdventureWorks data traps that silently change results: placeholder members, duplicate keys, partial months, constant shipping, empty columns."
---
# AdventureWorks data quirks

1. **Placeholder members.** CustomerKey -1 ('[Not Applicable]') is on every Reseller order line; ResellerKey -1 on every Internet line. For any customer question add `Exclude CustomerKey -1`; for reseller questions filter to the Reseller channel. Forgetting this adds a fake giant "customer".
2. **Products have history rows.** 397 Product rows, 295 real products. Never group by ProductKey: group by Product (name) or SKU, or one product appears several times.
3. **Customer names repeat.** 18,401 distinct names for 18,484 customers. Group by CustomerKey, show the name.
4. **Partial last month and year.** Data ends 2020-06-15. June 2020 has 15 days. FY2020 is 11.5 months. When comparing it with FY2019, say so or compare like-for-like periods.
5. **Date table runs past the data.** To 2021-06-30. Rows for FY2021 exist and are empty.
6. **No calendar-year column.** Date has Date, MonthKey (yyyymm), Month, Fiscal Year, Fiscal Quarter. Calendar year = a date range. **To group by calendar year** (sales by country and year, best country each year): never ask the writer for a 'year' column, it invents `Date[Year]` or `Date[Date].[Year]` and fails. Ask for one row per month using `Date[MonthKey]` (yyyymm) and the other grouping column, then add the months up by `MonthKey // 100` in run_python. A query for one specific year is fine as a date-range condition.
7. **Sales dates are integer keys** (OrderDateKey 20190315). The real date is Date[Date]. List both `Date` and `Date[Date]` in a handoff that filters by date.
8. **Channel lives in Sales Order**, not in Sales: filtering by channel needs `'Sales Order'[Channel]` in `columns`.
9. **Discount is 0 everywhere** (Unit Price Discount Pct). Do not answer discount questions with numbers.
10. **Shipping is constant.** Ship date = order date + 7 days, due date = order date + 10 days on every shipped line; nothing ships late. Orders after about 2020-06-08 have no ship date yet. Shipping-time questions have a trivial answer; say so.
11. **Territory 'Corporate HQ'** exists in the table but has no sales.
12. **Customers rarely order in consecutive months**, so monthly retention is near 0%. Use quarterly or longer windows for loyalty questions and say why.
13. **Saved measures:** only `Sales[Sales Amount by Due Date]`. All other totals are calculated in the query; leave `measures` empty.
14. **Date filters Sales one way only.** A customer, product or order does not filter the Date table, so `MAX(Date[Date])` for a customer returns the end of the whole calendar (2021-06-30), not their last order. Last/first order date per customer must come from `Sales[OrderDateKey]` (an integer such as 20190315). When requesting recency, first-order or last-order tables, list `Sales[OrderDateKey]` in `columns` and ask for the date in that key form.
