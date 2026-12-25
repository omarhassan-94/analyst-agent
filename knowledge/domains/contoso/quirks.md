---
description: "Contoso data traps: no customers or orders, sales not net of returns, mixed-level Geography, snowflake joins, lower-case channelKey, 2011-2013 coverage."
---
# Contoso data quirks

1. **No customers, no orders.** The fact table has no customer key or order number. Decline customer and order questions and name what is possible instead (store, channel, product, promotion, time).
2. **SalesAmount is not net of returns.** Returns are separate columns (ReturnAmount, ReturnQuantity). Report which definition you used. Total return amount is 97.14M, about 1.2% of sales.
3. **Coverage is 2011-2013** although Calendar runs 2005-2018. Questions about other years have no data. Do not report a missing year as zero.
4. **Calendar columns:** Year, QuarterOfYear (1 to 4, no year), MonthOfYear, MonthName, DayOfMonth, DayOfWeekName. For a quarter use Year plus QuarterOfYear. The date key in Sales and Calendar is a real date (DateKey).
5. **Category is two joins away.** Sales > Product > ProductSubcategory > ProductCategory. Product has no category column, only ProductSubcategoryKey. A handoff for a category question needs Product, ProductSubcategory and ProductCategory in `tables`. Two categories (Games and Toys, Home Appliances) have no sales.
6. **Geography is mixed-level.** Rows of type City, State/Province, Country/Region and Continent in one table; RegionCountryName is blank on continent rows. It is reached through Stores (Sales > Stores > Geography). Filter on country via Geography. **Sales only joins to City-level rows** (verified: `GeographyType` is 'City' for all 2,282,482 sales rows), so never filter or group on `GeographyType`; a filter like `GeographyType = Country/Region` returns no rows. `RegionCountryName`, `StateProvinceName` and `ContinentName` work directly, with no type filter.
7. **Stores include pseudo-stores** for the online (3), reseller (3) and catalog (1) channels. StoreType repeats the channel names. For physical-store questions use `StoreType = Store`.
8. **Column naming:** the channel key in Sales is `channelKey` (lower-case c). Several tables repeat a name for the table and the column (ProductCategory[ProductCategory], ProductSubcategory[ProductSubcategory]). Use exact names from schema.md.
9. **Numbers arrive formatted.** The engine returns currency as text ("$1,234.56"); the agent converts them. Do not treat them as text in Python.
10. **Bidirectional relationships** on Channel, Stores, Product, Promotion and Geography mean filters flow both ways; request simple grains and check the control totals.
11. **No saved measures.** Every total is calculated in the query; leave `measures` empty.
12. **Promotion 1 is 'No Discount'.** Most sales carry no promotion. To study promotions, exclude it or compare against it.
15. **Calendar has no `Date` column.** Its key is `Calendar[DateKey]` (a real date). A writer that writes `Calendar[Date]` fails with "column cannot be found" (seen in a monthly-sales-by-channel run, three attempts). Sales cover exactly 2011-01-01 to 2013-12-31, so "all sales" or "2011 to 2013" needs **no date filter**: group by `Calendar[Year]` and `Calendar[MonthOfYear]` and nothing else. Never write a date range such as "from 2011-01-01 to 2013-12-31" into the request text.
