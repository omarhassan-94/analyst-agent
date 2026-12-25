# AdventureWorks Sales: schema reference

Generated from the live semantic model (tables, columns, relationships) and a data profile. Use these exact names in handoffs. Names with spaces or special characters are written with single quotes in DAX; the writer handles that.

## Tables

| Table | Rows | Role |
|---|---|---|
| Customer | 18,485 | Internet customers (18,484) plus one placeholder row, CustomerKey -1 '[Not Applicable]', used by every reseller order line |
| Date | 1,461 | Calendar for 2017-07-01 to 2021-06-30 (1,461 days) but sales exist only to 2020-06-15, so FY2021 is empty |
| Product | 397 | Product catalogue with history rows: 397 rows but 295 distinct products/SKUs |
| Reseller | 702 | Resellers (701) plus placeholder ResellerKey -1 used by every internet order line |
| Sales | 121,253 | Fact table |
| Sales Order | 121,253 | One row per order line, same grain as Sales (1:1 through SalesOrderLineKey, filters both ways) |
| Sales Territory | 11 | Sales regions: 11 rows, 10 used by sales (Corporate HQ is never used) |
| Table | 4 | Helper table holding the category sort order |

## Relationships (many side -> one side)

- 'Product'[Category] -> 'Table'[Category]  (one-way filter: 'Table' filters 'Product')
- 'Sales'[CustomerKey] -> 'Customer'[CustomerKey]  (one-way filter: 'Customer' filters 'Sales')
- 'Sales'[ProductKey] -> 'Product'[ProductKey]  (one-way filter: 'Product' filters 'Sales')
- 'Sales'[ResellerKey] -> 'Reseller'[ResellerKey]  (one-way filter: 'Reseller' filters 'Sales')
- 'Sales'[SalesOrderLineKey] -> 'Sales Order'[SalesOrderLineKey]  (filters both ways: 'Sales Order' and 'Sales' filter each other)
- 'Sales'[SalesTerritoryKey] -> 'Sales Territory'[SalesTerritoryKey]  (one-way filter: 'Sales Territory' filters 'Sales')
- 'Sales'[OrderDateKey] -> 'Date'[DateKey]  (one-way filter: 'Date' filters 'Sales')
- 'Sales Order'[SalesOrderLineKey] -> 'Sales'[SalesOrderLineKey]  (filters both ways: 'Sales' and 'Sales Order' filter each other)

## Saved measures

- Sales[Sales Amount by Due Date] (Double)

There are no other saved measures: totals such as total sales, cost, margin and counts are not in the model, so the writer defines them inside the query. Do not list them under `measures` in a handoff.

## Customer

Internet customers (18,484) plus one placeholder row, CustomerKey -1 '[Not Applicable]', used by every reseller order line. Customer names are not unique: group by CustomerKey.

- `Customer[CustomerKey]`: Integer; 18,485 distinct; range -1 to 29483
- `Customer[Customer ID]`: Text; 18,485 distinct; e.g. 'AW00011003', 'AW00011002', 'AW00011000', '[Not Applicable]'
- `Customer[Customer]`: Text; 18,401 distinct; e.g. 'Aaron Baker', 'Aaron Alexander', 'Aaron Allen', '[Not Applicable]'; hierarchy Geography level 5
- `Customer[City]`: Text; 270 distinct; e.g. 'Baytown', 'Basingstoke Hants', 'Barstow', '[Not Applicable]'; hierarchy Geography level 3
- `Customer[State-Province]`: Text; 54 distinct; e.g. 'Bayern', 'Arizona', 'Alberta', '[Not Applicable]'; hierarchy Geography level 2
- `Customer[Country-Region]`: Text; 7 distinct; values: Australia, Canada, France, Germany, United Kingdom, United States, [Not Applicable]; hierarchy Geography level 1
- `Customer[Postal Code]`: Text; 324 distinct; e.g. '04838', '04139', '02184', '[Not Applicable]'; hierarchy Geography level 4

## Date

Calendar for 2017-07-01 to 2021-06-30 (1,461 days) but sales exist only to 2020-06-15, so FY2021 is empty. Fiscal year starts 1 July (FY2019 = 2018-07-01..2019-06-30). There is no calendar-year column: use Date[Date] ranges. MonthKey (yyyymm) exists but the schema tool does not list it.

- `Date[DateKey]`: Integer; 1,461 distinct; range 20170701 to 20210630
- `Date[Date]`: DateTime; 1,461 distinct; range 7/1/2017 12:00:00 AM to 6/30/2021 12:00:00 AM; hierarchy Fiscal level 4
- `Date[Fiscal Year]`: Text; 4 distinct; values: FY2018, FY2019, FY2020, FY2021; hierarchy Fiscal level 1
- `Date[Fiscal Quarter]`: Text; 16 distinct; values: FY2018 Q1, FY2018 Q2, FY2018 Q3, FY2018 Q4, FY2019 Q1, FY2019 Q2, FY2019 Q3, FY2019 Q4, FY2020 Q1, FY2020 Q2, FY2020 Q3, FY2020 Q4, FY2021 Q1, FY2021 Q2, FY2021 Q3, FY2021 Q4; hierarchy Fiscal level 2
- `Date[Month]`: DateTime; 48 distinct; range 7/1/2017 12:00:00 AM to 6/1/2021 12:00:00 AM; hierarchy Fiscal level 3
- `Date[Full Date]`: DateTime; 1,461 distinct; range 7/1/2017 12:00:00 AM to 6/30/2021 12:00:00 AM

## Product

Product catalogue with history rows: 397 rows but 295 distinct products/SKUs. Group by Product or SKU, never by ProductKey. Category > Subcategory > Product hierarchy; Model groups colour/size variants.

- `Product[ProductKey]`: Integer; 397 distinct; range 210 to 606
- `Product[SKU]`: Text; 295 distinct; e.g. 'BC-R205', 'BB-9108', 'BC-M005', 'BB-7421'
- `Product[Product]`: Text; 295 distinct; e.g. 'Chain', 'Bike Wash - Dissolver', 'Cable Lock', 'All-Purpose Bike Stand'; hierarchy Products level 4
- `Product[Standard Cost]`: Double; 134 distinct; range 0.8565 to 2171.2942
- `Product[Color]`: Text; 10 distinct; values: Black, Blue, Grey, Multi, NA, Red, Silver, Silver/Black, White, Yellow
- `Product[List Price]`: Double; 120 distinct; range 2.29 to 3578.27
- `Product[Model]`: Text; 119 distinct; e.g. 'Classic Vest', 'Cable Lock', 'Chain', 'Bike Wash'; hierarchy Products level 3
- `Product[Subcategory]`: Text; 37 distinct; e.g. 'Bottom Brackets', 'Bottles and Cages', 'Bike Racks', 'Bike Stands'; hierarchy Products level 2
- `Product[Category]`: Text; 4 distinct; values: Accessories, Bikes, Clothing, Components; hierarchy Products level 1
- `Product[Sorting]`: Integer; 4 distinct; range 1 to 4

## Reseller

Resellers (701) plus placeholder ResellerKey -1 used by every internet order line. Business Type: Specialty Bike Shop, Value Added Reseller, Warehouse.

- `Reseller[ResellerKey]`: Integer; 702 distinct; range -1 to 701
- `Reseller[Reseller ID]`: Text; 702 distinct; e.g. 'AW00000004', 'AW00000003', 'AW00000001', '[Not Applicable]'
- `Reseller[Business Type]`: Text; 4 distinct; values: Specialty Bike Shop, Value Added Reseller, Warehouse, [Not Applicable]
- `Reseller[Reseller]`: Text; 700 distinct; e.g. 'A Great Bicycle Company', 'A Cycle Shop', 'A Bike Store', '[Not Applicable]'; hierarchy Geography level 5
- `Reseller[City]`: Text; 452 distinct; e.g. 'Alhambra', 'Alexandria', 'Albany', '[Not Applicable]'; hierarchy Geography level 3
- `Reseller[State-Province]`: Text; 66 distinct; e.g. 'Bayern', 'Alberta', 'Arizona', '[Not Applicable]'; hierarchy Geography level 2
- `Reseller[Country-Region]`: Text; 7 distinct; values: Australia, Canada, France, Germany, United Kingdom, United States, [Not Applicable]; hierarchy Geography level 1
- `Reseller[Postal Code]`: Text; 502 distinct; e.g. '02093', '02062', '01906', '[Not Applicable]'; hierarchy Geography level 4

## Sales

Fact table. One row per order line (121,253). Holds the amounts and the keys to every dimension. Sales Amount is revenue; Total Product Cost is cost of goods; margin = Sales Amount - Total Product Cost. Dates are integer keys (yyyymmdd), join them to Date[DateKey].

- `Sales[SalesOrderLineKey]`: Integer; 121,253 distinct; range 43659001 to 75123003
- `Sales[ResellerKey]`: Integer; 636 distinct; range -1 to 701
- `Sales[CustomerKey]`: Integer; 18,485 distinct; range -1 to 29483
- `Sales[ProductKey]`: Integer; 350 distinct; range 212 to 606
- `Sales[OrderDateKey]`: Integer; 1,081 distinct; range 20170701 to 20200615
- `Sales[DueDateKey]`: Integer; 1,081 distinct; range 20170711 to 20200625
- `Sales[ShipDateKey]`: Integer; 1,075 distinct; range 20170708 to 20200615
- `Sales[SalesTerritoryKey]`: Integer; 10 distinct; range 1 to 10
- `Sales[Order Quantity]`: Integer; 41 distinct; range 1 to 44
- `Sales[Unit Price]`: Double; 275 distinct; range 1.3282 to 3578.27
- `Sales[Extended Amount]`: Double; 1,444 distinct; range 1.374 to 30992.91
- `Sales[Unit Price Discount Pct]`: Integer; 1 distinct; range 0 to 0
- `Sales[Product Standard Cost]`: Double; 125 distinct; range 0.8565 to 2171.2942
- `Sales[Total Product Cost]`: Double; 1,453 distinct; range 0.8565 to 38530.3854
- `Sales[Sales Amount]`: Double; 1,464 distinct; range 1.374 to 27893.619

## Sales Order

One row per order line, same grain as Sales (1:1 through SalesOrderLineKey, filters both ways). Holds the order number and the channel. Orders = distinct count of [Sales Order] (31,455). Channel is Internet or Reseller.

- `Sales Order[Channel]`: Text; 2 distinct; values: Internet, Reseller
- `Sales Order[SalesOrderLineKey]`: Integer; 121,253 distinct; range 43659001 to 75123003
- `Sales Order[Sales Order]`: Text; 31,455 distinct; e.g. 'SO43663', 'SO43662', 'SO43660', 'SO43659'; hierarchy Sales Orders level 1
- `Sales Order[Sales Order Line]`: Text; 121,253 distinct; e.g. 'SO43659 - 2', 'SO43659 - 11', 'SO43659 - 12', 'SO43659 - 1'; hierarchy Sales Orders level 2

## Sales Territory

Sales regions: 11 rows, 10 used by sales (Corporate HQ is never used). Group > Country > Region.

- `Sales Territory[SalesTerritoryKey]`: Integer; 11 distinct; range 1 to 11
- `Sales Territory[Region]`: Text; 11 distinct; values: Australia, Canada, Central, Corporate HQ, France, Germany, Northeast, Northwest, Southeast, Southwest, United Kingdom; hierarchy Sales Territories level 3
- `Sales Territory[Country]`: Text; 7 distinct; values: Australia, Canada, Corporate HQ, France, Germany, United Kingdom, United States; hierarchy Sales Territories level 2
- `Sales Territory[Group]`: Text; 4 distinct; values: Corporate HQ, Europe, North America, Pacific; hierarchy Sales Territories level 1

## Table

Helper table holding the category sort order. Related to Product[Category]. Not for analysis.

- `Table[Category]`: Text; 4 distinct; values: Accessories, Bikes, Clothing, Components
- `Table[Sorting]`: Integer; 4 distinct; range 1 to 4
