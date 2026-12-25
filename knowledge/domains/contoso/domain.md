---
description: "Contoso Sales overview: what it covers, date range, keywords, limits (no customers or orders), control totals. Read first for any Contoso question."
---
# Contoso Sales

**Business:** a consumer-electronics retailer (computers, cameras, TVs, phones, audio, music and movies) selling through four channels: physical stores, online, resellers and catalog, across Asia, Europe and North America.
**Model:** "Contoso Sales Sample for Power BI Desktop". One fact table (Sales) and a snowflake of dimensions (Product > ProductSubcategory > ProductCategory; Stores > Geography), plus Calendar, Channel and Promotion. Read-only.
**Route here when the question mentions:** stores, store type or status, channels (Online, Catalog, Reseller, Store), promotions, brands, manufacturers, class (Economy/Regular/Deluxe), computers, cameras, TV and video, cell phones, returns, discounts, 2011 to 2013.

## Coverage
- Sales rows from **2011-01-01 to 2013-12-31** (2,282,482 rows). The Calendar table spans 2005 to 2018 but years outside 2011-2013 have no sales. "Latest year" = 2013, "today" = 2013-12-31 unless the user says otherwise. All three years are complete.
- Calendar years only (Year, QuarterOfYear, MonthOfYear). There is no fiscal calendar.
- Currency: US dollars. The engine returns currency values as formatted text; the agent converts them to numbers.

## What you can answer
Sales, cost, margin, units, discounts and returns by product, brand, manufacturer, class, category, subcategory, store, store type, country, continent, channel, promotion and time; shares and rankings; discount and return rates; promotion effects; store performance (including closed stores); period comparisons (month, quarter, year, year to date, rolling 3 months).
## What you cannot answer (say so, do not approximate)
Anything about **customers or orders**: there is no customer key and no order number. That rules out customer counts, repeat purchase, retention, cohorts, RFM, average order value, basket analysis and units per order. Also: profit after operating costs, budgets, inventory, anything outside 2011-2013.

## Control totals (reconcile every result with these)
| Scope | Value |
|---|---|
| All data: Sales Amount | 8,341,224,364.83 |
| Total cost / gross margin | 3,552,407,480.39 / 4,788,816,884.44 (57.4%) |
| Units (SalesQuantity) | 36,900,410 |
| Discount amount / return amount | 126,713,948.69 / 97,143,152.91 |
| Return quantity | 326,308 |
| By year | 2011: 3,144.39M; 2012: 2,642.41M; 2013: 2,554.42M |
| By channel | Store 4,854.70M; Online 1,686.07M; Reseller 1,104.55M; Catalog 695.90M |
| By category | Computers 3,209.43M; Cameras and camcorders 2,562.02M; TV and Video 1,360.12M; Cell phones 892.23M; Music, Movies and Audio Books 165.80M; Audio 151.61M |

Files: `schema.md` (tables, columns, values), `glossary.md`, `quirks.md`, `playbooks.md`.
