---
description: "AdventureWorks Sales overview: what it covers, date range, keywords, control totals. Read first for any AdventureWorks question."
---
# AdventureWorks Sales

**Business:** a bicycle manufacturer selling bikes, components, clothing and accessories to consumers online (Internet channel) and to resellers (Reseller channel) in six countries.
**Model:** Power BI semantic model "AdventureWorks Sales" in Fabric. 7 business tables around one fact table (Sales). Read-only.
**Route here when the question mentions:** bikes, mountain/road/touring bikes, components, helmets, resellers, business type, internet orders, fiscal year (FY2019), territories (Northwest, Southwest, Canada, Europe group), customers' orders.

## Coverage
- Orders from **2017-07-01 to 2020-06-15**. June 2020 is a partial month; FY2020 (ends 2020-06-30) has data only to 15 June. The Date table runs to 2021-06-30 and FY2021 is empty: never report it as zero sales.
- "Today" for the purposes of relative terms (last month, YTD, run rate) is **2020-06-15** unless the user says otherwise. Latest full month: May 2020. Latest full fiscal year: FY2019.
- Fiscal year starts 1 July: FY2018 = 2017-07-01..2018-06-30, FY2019 = 2018-07-01..2019-06-30, FY2020 = 2019-07-01..2020-06-30.

## What you can answer
Sales, cost, margin and units by product, category, country, territory, reseller type, channel and time; rankings and shares; period comparisons and trends; customer behaviour for internet customers (orders, repeat purchase, retention, segments, co-purchases); price-volume-mix; order lines and order counts; shipping times (constant).
## What you cannot answer (say so)
Discounts (the discount column is 0 on every row), returns, inventory, budgets or targets, customer attributes beyond country/city, reseller customer behaviour (resellers are accounts, and reseller orders carry no customer), anything after 2020-06-15.

## Control totals (reconcile every result with these)
| Scope | Sales Amount |
|---|---|
| All data | 109,809,274 (Reseller 80,450,597; Internet 29,358,677) |
| Order lines / orders / customers | 121,253 / 31,455 / 18,484 |
| FY2018 | 23.86M (Reseller 16.29M) |
| FY2019 | 34.07M (Reseller 27.92M) |
| FY2020 (to 15 Jun) | 51.88M (Reseller 36.24M) |
| Calendar 2018 | Reseller 24.14M, Internet 6.37M |
| Calendar 2019 | Reseller 32.20M, Internet 10.69M |
| Calendar 2020 (to 15 Jun) | Reseller 16.04M, Internet 8.43M |
| By category (all data) | Bikes 94.62M, Components 11.80M, Clothing 2.12M, Accessories 1.27M |
| Gross margin, all data | 12.55M (11.4%) |

Files: `schema.md` (tables, columns, values), `glossary.md` (definitions), `quirks.md` (data traps), `playbooks.md` (recipes by question type).
