# Daily run rate, projections, weekdays, shipping times, unshipped orders

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## run rate top

Request:
```json
{
 "request": "What are the top 3 product values by sales per day over the 90 days up to 2019-04-02?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-01-03 to 2019-04-02",
  "Daily Run Rate = total sales divided by 90",
  "Top 3"
 ],
 "output_columns": [
  "Product",
  "Daily Run Rate"
 ],
 "sort": "Daily Run Rate descending"
}
```

Query:
```dax
EVALUATE
TOPN(
    3,
    SUMMARIZECOLUMNS(
        'Product'[Product],
        DATESBETWEEN('Date'[Date], DATE(2019,1,3), DATE(2019,4,2)),
        "Daily Run Rate", DIVIDE(SUM(Sales[Sales Amount]), 90)
    ),
    [Daily Run Rate], DESC
)
ORDER BY [Daily Run Rate] DESC
```

## run rate top

Request:
```json
{
 "request": "Rank product by daily sales run rate (total sales divided by 7 days) from 2019-01-17 to 2019-01-23 and keep the top 5.",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-01-17 to 2019-01-23",
  "Daily Run Rate = total sales divided by 7",
  "Top 5"
 ],
 "output_columns": [
  "Product",
  "Daily Run Rate"
 ],
 "sort": "Daily Run Rate descending"
}
```

Query:
```dax
EVALUATE
TOPN(
    5,
    SUMMARIZECOLUMNS(
        'Product'[Product],
        DATESBETWEEN('Date'[Date], DATE(2019,1,17), DATE(2019,1,23)),
        "Daily Run Rate", DIVIDE(SUM(Sales[Sales Amount]), 7)
    ),
    [Daily Run Rate], DESC
)
ORDER BY [Daily Run Rate] DESC
```

## run rate compare

Request:
```json
{
 "request": "Show the recent and prior daily run rate and the change per product category (recent = 30 days to 2019-04-03).",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Recent window: 2019-03-05 to 2019-04-03",
  "Prior window: 2019-02-03 to 2019-03-04",
  "Daily Run Rate = total sales divided by 30"
 ],
 "output_columns": [
  "Category",
  "Recent Daily Rate",
  "Prior Daily Rate",
  "Change %"
 ],
 "sort": "by Category"
}
```

Query:
```dax
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Recent Daily Rate", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,3,5), DATE(2019,4,3))), 30),
    "Prior Daily Rate", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,2,3), DATE(2019,3,4))), 30),
    "Change %", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,3,5), DATE(2019,4,3))) - CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,2,3), DATE(2019,3,4))), CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,2,3), DATE(2019,3,4))))
)
ORDER BY 'Product'[Category]
```

## run rate compare

Request:
```json
{
 "request": "For each product category, compare the daily sales rate of the last 14 days up to 2019-08-17 with the 14 days before.",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Recent window: 2019-08-04 to 2019-08-17",
  "Prior window: 2019-07-21 to 2019-08-03",
  "Daily Run Rate = total sales divided by 14"
 ],
 "output_columns": [
  "Category",
  "Recent Daily Rate",
  "Prior Daily Rate",
  "Change %"
 ],
 "sort": "by Category"
}
```

Query:
```dax
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Recent Daily Rate", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,8,4), DATE(2019,8,17))), 14),
    "Prior Daily Rate", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,7,21), DATE(2019,8,3))), 14),
    "Change %", DIVIDE(CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,8,4), DATE(2019,8,17))) - CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,7,21), DATE(2019,8,3))), CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,7,21), DATE(2019,8,3))))
)
ORDER BY 'Product'[Category]
```

## projected year

Request:
```json
{
 "request": "Project FY2018 sales for the whole fiscal year from the daily rate up to 2018-01-09.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Date]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year FY2018 runs 2017-07-01 to 2018-06-30",
  "Sales to date from 2017-07-01 to 2018-01-09",
  "Projected Full Year = sales to date divided by days elapsed, times days in the fiscal year"
 ],
 "output_columns": [
  "Sales to Date",
  "Days Elapsed",
  "Projected Full Year"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR ToDate = CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2017,7,1), DATE(2018,1,9)))
    VAR DaysElapsed = DATEDIFF(DATE(2017,7,1), DATE(2018,1,9), DAY) + 1
    VAR DaysInYear = DATEDIFF(DATE(2017,7,1), DATE(2018,6,30), DAY) + 1
EVALUATE
ROW(
    "Sales to Date", ToDate,
    "Days Elapsed", DaysElapsed,
    "Projected Full Year", DIVIDE(ToDate, DaysElapsed) * DaysInYear
)
```

## projected year

Request:
```json
{
 "request": "If FY2020 keeps selling at its pace up to 2019-09-06, what will full-year sales reach?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Date]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year FY2020 runs 2019-07-01 to 2020-06-30",
  "Sales to date from 2019-07-01 to 2019-09-06",
  "Projected Full Year = sales to date divided by days elapsed, times days in the fiscal year"
 ],
 "output_columns": [
  "Sales to Date",
  "Days Elapsed",
  "Projected Full Year"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR ToDate = CALCULATE(SUM(Sales[Sales Amount]), DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,9,6)))
    VAR DaysElapsed = DATEDIFF(DATE(2019,7,1), DATE(2019,9,6), DAY) + 1
    VAR DaysInYear = DATEDIFF(DATE(2019,7,1), DATE(2020,6,30), DAY) + 1
EVALUATE
ROW(
    "Sales to Date", ToDate,
    "Days Elapsed", DaysElapsed,
    "Projected Full Year", DIVIDE(ToDate, DaysElapsed) * DaysInYear
)
```

## by weekday

Request:
```json
{
 "request": "Show orders and sales by weekday (Monday is 1).",
 "tables": [
  "Date",
  "Sales Order",
  "Sales"
 ],
 "columns": [
  "Date[Date]",
  "Sales Order[Sales Order]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Weekday Number: 1 = Monday to 7 = Sunday"
 ],
 "output_columns": [
  "Weekday Number",
  "Orders",
  "Total Sales"
 ],
 "sort": "by weekday"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    MEASURE Sales[Order Count] = DISTINCTCOUNT('Sales Order'[Sales Order])
    VAR PerDay = ADDCOLUMNS(VALUES('Date'[Date]), "@Sales", [Total Sales], "@Orders", [Order Count], "Weekday Number", WEEKDAY('Date'[Date], 2))
EVALUATE
FILTER(
    GROUPBY(
        PerDay,
        [Weekday Number],
        "Orders", SUMX(CURRENTGROUP(), [@Orders]),
        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])
    ),
    NOT ISBLANK([Weekday Number])
)
ORDER BY [Weekday Number]
```

## by weekday

Request:
```json
{
 "request": "Show orders and sales by weekday for Blue products (Monday is 1).",
 "tables": [
  "Date",
  "Sales Order",
  "Sales",
  "Product"
 ],
 "columns": [
  "Date[Date]",
  "Sales Order[Sales Order]",
  "Sales[Sales Amount]",
  "Product[Color]"
 ],
 "measures": [],
 "filters": [
  "Weekday Number: 1 = Monday to 7 = Sunday",
  "Product color = Blue"
 ],
 "output_columns": [
  "Weekday Number",
  "Orders",
  "Total Sales"
 ],
 "sort": "by weekday"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    MEASURE Sales[Order Count] = DISTINCTCOUNT('Sales Order'[Sales Order])
    VAR PerDay = ADDCOLUMNS(VALUES('Date'[Date]), "@Sales", CALCULATE([Total Sales], TREATAS({ "Blue" }, 'Product'[Color])), "@Orders", CALCULATE([Order Count], TREATAS({ "Blue" }, 'Product'[Color])), "Weekday Number", WEEKDAY('Date'[Date], 2))
EVALUATE
FILTER(
    GROUPBY(
        PerDay,
        [Weekday Number],
        "Orders", SUMX(CURRENTGROUP(), [@Orders]),
        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])
    ),
    NOT ISBLANK([Weekday Number])
)
ORDER BY [Weekday Number]
```

## ship days

Request:
```json
{
 "request": "Show the average order-to-ship time and the count of unshipped orders per fiscal year.",
 "tables": [
  "Date",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[ShipDateKey]",
  "Sales[OrderDateKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Days to ship = ship date minus order date, for shipped lines",
  "Unshipped = no ship date"
 ],
 "output_columns": [
  "Fiscal Year",
  "Average Days to Ship",
  "Unshipped Orders"
 ],
 "sort": "by Fiscal Year"
}
```

Query:
```dax
EVALUATE
FILTER(
SUMMARIZECOLUMNS(
    'Date'[Fiscal Year],
    "Average Days to Ship", AVERAGEX(FILTER(Sales, NOT ISBLANK(Sales[ShipDateKey])), DATEDIFF(DATE(INT(Sales[OrderDateKey] / 10000), MOD(INT(Sales[OrderDateKey] / 100), 100), MOD(Sales[OrderDateKey], 100)), DATE(INT(Sales[ShipDateKey] / 10000), MOD(INT(Sales[ShipDateKey] / 100), 100), MOD(Sales[ShipDateKey], 100)), DAY)),
    "Unshipped Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0
),
    NOT ISBLANK([Average Days to Ship])
)
ORDER BY 'Date'[Fiscal Year]
```

## ship days

Request:
```json
{
 "request": "By product category, how many days does it take on average to ship an order, and how many orders have not shipped yet?",
 "tables": [
  "Product",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Product[Category]",
  "Sales[ShipDateKey]",
  "Sales[OrderDateKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Days to ship = ship date minus order date, for shipped lines",
  "Unshipped = no ship date"
 ],
 "output_columns": [
  "Category",
  "Average Days to Ship",
  "Unshipped Orders"
 ],
 "sort": "by Category"
}
```

Query:
```dax
EVALUATE
FILTER(
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Average Days to Ship", AVERAGEX(FILTER(Sales, NOT ISBLANK(Sales[ShipDateKey])), DATEDIFF(DATE(INT(Sales[OrderDateKey] / 10000), MOD(INT(Sales[OrderDateKey] / 100), 100), MOD(Sales[OrderDateKey], 100)), DATE(INT(Sales[ShipDateKey] / 10000), MOD(INT(Sales[ShipDateKey] / 100), 100), MOD(Sales[ShipDateKey], 100)), DAY)),
    "Unshipped Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0
),
    NOT ISBLANK([Average Days to Ship])
)
ORDER BY 'Product'[Category]
```

## unshipped orders

Request:
```json
{
 "request": "Count the orders still waiting to ship for each product category, with the share of all orders.",
 "tables": [
  "Product",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Product[Category]",
  "Sales[ShipDateKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Unshipped = no ship date"
 ],
 "output_columns": [
  "Category",
  "Unshipped Orders",
  "Share of Orders"
 ],
 "sort": "by Category"
}
```

Query:
```dax
EVALUATE
FILTER(
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Unshipped Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0,
    "Share of Orders", DIVIDE(CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0, DISTINCTCOUNT('Sales Order'[Sales Order]))
),
    NOT ISBLANK([Share of Orders])
)
ORDER BY 'Product'[Category]
```

## unshipped orders

Request:
```json
{
 "request": "How many orders have not shipped yet by sales channel, and what share of orders is that?",
 "tables": [
  "Sales Order",
  "Sales"
 ],
 "columns": [
  "Sales Order[Channel]",
  "Sales[ShipDateKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Unshipped = no ship date"
 ],
 "output_columns": [
  "Channel",
  "Unshipped Orders",
  "Share of Orders"
 ],
 "sort": "by Channel"
}
```

Query:
```dax
EVALUATE
FILTER(
SUMMARIZECOLUMNS(
    'Sales Order'[Channel],
    "Unshipped Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0,
    "Share of Orders", DIVIDE(CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), Sales[ShipDateKey] = BLANK()) + 0, DISTINCTCOUNT('Sales Order'[Sales Order]))
),
    NOT ISBLANK([Share of Orders])
)
ORDER BY 'Sales Order'[Channel]
```
