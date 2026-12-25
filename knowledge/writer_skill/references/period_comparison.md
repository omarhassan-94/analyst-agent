# Comparing a period with an earlier one (week, month, quarter, year to date, same day last week or month)

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## compare week

Request:
```json
{
 "request": "Show current week versus previous week units sold, taking the current period as 2020-02-03 to 2020-02-09.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2020-02-03 to 2020-02-09",
  "Previous = 2020-01-27 to 2020-02-02"
 ],
 "output_columns": [
  "Current Week",
  "Previous Week",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2020,2,3), DATE(2020,2,9)))
    VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2020,1,27), DATE(2020,2,2)))
EVALUATE
ROW(
    "Current Week", CurrentValue,
    "Previous Week", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare week

Request:
```json
{
 "request": "How did units sold in 2019-03-04 to 2019-03-10 change against 2019-02-25 to 2019-03-03?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-03-04 to 2019-03-10",
  "Previous = 2019-02-25 to 2019-03-03"
 ],
 "output_columns": [
  "Current Week",
  "Previous Week",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,3,4), DATE(2019,3,10)))
    VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,2,25), DATE(2019,3,3)))
EVALUATE
ROW(
    "Current Week", CurrentValue,
    "Previous Week", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare week by

Request:
```json
{
 "request": "Show current week versus previous week sales by product category, taking the current period as 2020-02-03 to 2020-02-09.",
 "tables": [
  "Sales",
  "Date",
  "Product"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Current = 2020-02-03 to 2020-02-09",
  "Previous = 2020-01-27 to 2020-02-02"
 ],
 "output_columns": [
  "Category",
  "Current Week",
  "Previous Week",
  "Growth %"
 ],
 "sort": "by product category"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Current Week", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2020,2,3), DATE(2020,2,9))),
    "Previous Week", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2020,1,27), DATE(2020,2,2))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2020,2,3), DATE(2020,2,9)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2020,1,27), DATE(2020,2,2)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Product'[Category]
```

## compare week by

Request:
```json
{
 "request": "Show current week versus previous week sales by product category, taking the current period as 2019-03-25 to 2019-03-31.",
 "tables": [
  "Sales",
  "Date",
  "Product"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-03-25 to 2019-03-31",
  "Previous = 2019-03-18 to 2019-03-24"
 ],
 "output_columns": [
  "Category",
  "Current Week",
  "Previous Week",
  "Growth %"
 ],
 "sort": "by product category"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Current Week", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,3,25), DATE(2019,3,31))),
    "Previous Week", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,3,18), DATE(2019,3,24))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,3,25), DATE(2019,3,31)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,3,18), DATE(2019,3,24)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Product'[Category]
```

## compare month

Request:
```json
{
 "request": "Compare sales for 2018-08-01 to 2018-08-31 with 2018-07-01 to 2018-07-31, including growth.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2018-08-01 to 2018-08-31",
  "Previous = 2018-07-01 to 2018-07-31"
 ],
 "output_columns": [
  "Current Month",
  "Previous Month",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,8,1), DATE(2018,8,31)))
    VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,7,31)))
EVALUATE
ROW(
    "Current Month", CurrentValue,
    "Previous Month", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare month

Request:
```json
{
 "request": "Compare sales for 2019-07-01 to 2019-07-31 with 2019-06-01 to 2019-06-30, including growth.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-07-01 to 2019-07-31",
  "Previous = 2019-06-01 to 2019-06-30"
 ],
 "output_columns": [
  "Current Month",
  "Previous Month",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,7,31)))
    VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,6,1), DATE(2019,6,30)))
EVALUATE
ROW(
    "Current Month", CurrentValue,
    "Previous Month", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare month by

Request:
```json
{
 "request": "How did sales by product category in 2019-10-01 to 2019-10-31 change against 2019-09-01 to 2019-09-30?",
 "tables": [
  "Sales",
  "Date",
  "Product"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-10-01 to 2019-10-31",
  "Previous = 2019-09-01 to 2019-09-30"
 ],
 "output_columns": [
  "Category",
  "Current Month",
  "Previous Month",
  "Growth %"
 ],
 "sort": "by product category"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Current Month", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,10,31))),
    "Previous Month", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,9,1), DATE(2019,9,30))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,10,31)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,9,1), DATE(2019,9,30)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Product'[Category]
```

## compare month by

Request:
```json
{
 "request": "How did sales by territory group in 2019-05-01 to 2019-05-31 change against 2019-04-01 to 2019-04-30?",
 "tables": [
  "Sales",
  "Date",
  "Sales Territory"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Sales Territory[Group]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-05-01 to 2019-05-31",
  "Previous = 2019-04-01 to 2019-04-30"
 ],
 "output_columns": [
  "Group",
  "Current Month",
  "Previous Month",
  "Growth %"
 ],
 "sort": "by territory group"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Territory'[Group],
    "Current Month", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,5,1), DATE(2019,5,31))),
    "Previous Month", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,4,1), DATE(2019,4,30))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,5,1), DATE(2019,5,31)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,4,1), DATE(2019,4,30)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Sales Territory'[Group]
```

## compare month yoy

Request:
```json
{
 "request": "How did units sold in 2020-01-01 to 2020-01-03 change against 2019-01-01 to 2019-01-03?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2020-01-01 to 2020-01-03",
  "Previous = 2019-01-01 to 2019-01-03"
 ],
 "output_columns": [
  "Current Period",
  "Same Period Last Year",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2020,1,1), DATE(2020,1,3)))
    VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,1,1), DATE(2019,1,3)))
EVALUATE
ROW(
    "Current Period", CurrentValue,
    "Same Period Last Year", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare month yoy

Request:
```json
{
 "request": "Show current period versus same period last year units sold, taking the current period as 2019-01-01 to 2019-01-29.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-01-01 to 2019-01-29",
  "Previous = 2018-01-01 to 2018-01-29"
 ],
 "output_columns": [
  "Current Period",
  "Same Period Last Year",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,1,1), DATE(2019,1,29)))
    VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,1,1), DATE(2018,1,29)))
EVALUATE
ROW(
    "Current Period", CurrentValue,
    "Same Period Last Year", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare month yoy by

Request:
```json
{
 "request": "Compare units sold by sales channel for 2019-09-01 to 2019-09-13 with 2018-09-01 to 2018-09-13, including growth.",
 "tables": [
  "Sales",
  "Date",
  "Sales Order"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]",
  "Sales Order[Channel]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-09-01 to 2019-09-13",
  "Previous = 2018-09-01 to 2018-09-13"
 ],
 "output_columns": [
  "Channel",
  "Current Period",
  "Same Period Last Year",
  "Growth %"
 ],
 "sort": "by sales channel"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Order'[Channel],
    "Current Period", CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,9,1), DATE(2019,9,13))),
    "Same Period Last Year", CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,9,1), DATE(2018,9,13))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2019,9,1), DATE(2019,9,13)))
        VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,9,1), DATE(2018,9,13)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Sales Order'[Channel]
```

## compare month yoy by

Request:
```json
{
 "request": "How did product cost by product category in 2019-10-01 to 2019-10-04 change against 2018-10-01 to 2018-10-04?",
 "tables": [
  "Sales",
  "Date",
  "Product"
 ],
 "columns": [
  "Sales[Total Product Cost]",
  "Date[Date]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-10-01 to 2019-10-04",
  "Previous = 2018-10-01 to 2018-10-04"
 ],
 "output_columns": [
  "Category",
  "Current Period",
  "Same Period Last Year",
  "Growth %"
 ],
 "sort": "by product category"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Cost] = SUM(Sales[Total Product Cost])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Current Period", CALCULATE([Total Cost], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,10,4))),
    "Same Period Last Year", CALCULATE([Total Cost], DATESBETWEEN('Date'[Date], DATE(2018,10,1), DATE(2018,10,4))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Cost], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,10,4)))
        VAR PreviousValue = CALCULATE([Total Cost], DATESBETWEEN('Date'[Date], DATE(2018,10,1), DATE(2018,10,4)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Product'[Category]
```

## compare quarter

Request:
```json
{
 "request": "How did units sold in 2018-07-01 to 2018-09-30 change against 2018-04-01 to 2018-06-30?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2018-07-01 to 2018-09-30",
  "Previous = 2018-04-01 to 2018-06-30"
 ],
 "output_columns": [
  "Current Quarter",
  "Previous Quarter",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,9,30)))
    VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,4,1), DATE(2018,6,30)))
EVALUATE
ROW(
    "Current Quarter", CurrentValue,
    "Previous Quarter", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare quarter

Request:
```json
{
 "request": "How did sales in 2019-07-01 to 2019-09-30 change against 2019-04-01 to 2019-06-30?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-07-01 to 2019-09-30",
  "Previous = 2019-04-01 to 2019-06-30"
 ],
 "output_columns": [
  "Current Quarter",
  "Previous Quarter",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,9,30)))
    VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,4,1), DATE(2019,6,30)))
EVALUATE
ROW(
    "Current Quarter", CurrentValue,
    "Previous Quarter", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare quarter by

Request:
```json
{
 "request": "How did units sold by country in 2018-10-01 to 2018-12-31 change against 2018-07-01 to 2018-09-30?",
 "tables": [
  "Sales",
  "Date",
  "Sales Territory"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]",
  "Sales Territory[Country]"
 ],
 "measures": [],
 "filters": [
  "Current = 2018-10-01 to 2018-12-31",
  "Previous = 2018-07-01 to 2018-09-30"
 ],
 "output_columns": [
  "Country",
  "Current Quarter",
  "Previous Quarter",
  "Growth %"
 ],
 "sort": "by country"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Territory'[Country],
    "Current Quarter", CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,10,1), DATE(2018,12,31))),
    "Previous Quarter", CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,9,30))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,10,1), DATE(2018,12,31)))
        VAR PreviousValue = CALCULATE([Units Sold], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,9,30)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Sales Territory'[Country]
```

## compare quarter by

Request:
```json
{
 "request": "Show current quarter versus previous quarter sales by region, taking the current period as 2019-10-01 to 2019-12-31.",
 "tables": [
  "Sales",
  "Date",
  "Sales Territory"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Sales Territory[Region]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-10-01 to 2019-12-31",
  "Previous = 2019-07-01 to 2019-09-30"
 ],
 "output_columns": [
  "Region",
  "Current Quarter",
  "Previous Quarter",
  "Growth %"
 ],
 "sort": "by region"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Territory'[Region],
    "Current Quarter", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,12,31))),
    "Previous Quarter", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,9,30))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,10,1), DATE(2019,12,31)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,9,30)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Sales Territory'[Region]
```

## compare fytd

Request:
```json
{
 "request": "How did sales in 2018-07-01 to 2019-04-02 change against 2017-07-01 to 2018-04-02?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2018-07-01 to 2019-04-02",
  "Previous = 2017-07-01 to 2018-04-02"
 ],
 "output_columns": [
  "Fiscal YTD",
  "Prior Fiscal YTD",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2019,4,2)))
    VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2017,7,1), DATE(2018,4,2)))
EVALUATE
ROW(
    "Fiscal YTD", CurrentValue,
    "Prior Fiscal YTD", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare fytd

Request:
```json
{
 "request": "How did sales in 2019-07-01 to 2020-04-04 change against 2018-07-01 to 2019-04-04?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-07-01 to 2020-04-04",
  "Previous = 2018-07-01 to 2019-04-04"
 ],
 "output_columns": [
  "Fiscal YTD",
  "Prior Fiscal YTD",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2020,4,4)))
    VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2019,4,4)))
EVALUATE
ROW(
    "Fiscal YTD", CurrentValue,
    "Prior Fiscal YTD", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare fytd by

Request:
```json
{
 "request": "Compare sales by product category for 2019-07-01 to 2019-10-24 with 2018-07-01 to 2018-10-24, including growth.",
 "tables": [
  "Sales",
  "Date",
  "Product"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-07-01 to 2019-10-24",
  "Previous = 2018-07-01 to 2018-10-24"
 ],
 "output_columns": [
  "Category",
  "Fiscal YTD",
  "Prior Fiscal YTD",
  "Growth %"
 ],
 "sort": "by product category"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Fiscal YTD", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,10,24))),
    "Prior Fiscal YTD", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,10,24))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,10,24)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2018,10,24)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Product'[Category]
```

## compare fytd by

Request:
```json
{
 "request": "How did sales by country in 2019-07-01 to 2020-04-30 change against 2018-07-01 to 2019-04-30?",
 "tables": [
  "Sales",
  "Date",
  "Sales Territory"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]",
  "Sales Territory[Country]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-07-01 to 2020-04-30",
  "Previous = 2018-07-01 to 2019-04-30"
 ],
 "output_columns": [
  "Country",
  "Fiscal YTD",
  "Prior Fiscal YTD",
  "Growth %"
 ],
 "sort": "by country"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Territory'[Country],
    "Fiscal YTD", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2020,4,30))),
    "Prior Fiscal YTD", CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2019,4,30))),
    "Growth %",
        VAR CurrentValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2020,4,30)))
        VAR PreviousValue = CALCULATE([Total Sales], DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2019,4,30)))
        RETURN DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
ORDER BY 'Sales Territory'[Country]
```

## compare day vs last week

Request:
```json
{
 "request": "How did sales in 2019-05-09 change against 2019-05-02?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-05-09",
  "Previous = 2019-05-02"
 ],
 "output_columns": [
  "Current Day",
  "Same Day Last Week",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,5,9))
    VAR PreviousValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,5,2))
EVALUATE
ROW(
    "Current Day", CurrentValue,
    "Same Day Last Week", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare day vs last week

Request:
```json
{
 "request": "Show current day versus same day last week units sold, taking the current period as 2020-03-03.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2020-03-03",
  "Previous = 2020-02-25"
 ],
 "output_columns": [
  "Current Day",
  "Same Day Last Week",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR CurrentValue = CALCULATE([Units Sold], 'Date'[Date] = DATE(2020,3,3))
    VAR PreviousValue = CALCULATE([Units Sold], 'Date'[Date] = DATE(2020,2,25))
EVALUATE
ROW(
    "Current Day", CurrentValue,
    "Same Day Last Week", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare day vs last month

Request:
```json
{
 "request": "Show current day versus same day last month sales, taking the current period as 2019-06-09.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-06-09",
  "Previous = 2019-05-09"
 ],
 "output_columns": [
  "Current Day",
  "Same Day Last Month",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,6,9))
    VAR PreviousValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,5,9))
EVALUATE
ROW(
    "Current Day", CurrentValue,
    "Same Day Last Month", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```

## compare day vs last month

Request:
```json
{
 "request": "Compare sales for 2019-04-03 with 2019-03-03, including growth.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Current = 2019-04-03",
  "Previous = 2019-03-03"
 ],
 "output_columns": [
  "Current Day",
  "Same Day Last Month",
  "Growth %"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR CurrentValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,4,3))
    VAR PreviousValue = CALCULATE([Total Sales], 'Date'[Date] = DATE(2019,3,3))
EVALUATE
ROW(
    "Current Day", CurrentValue,
    "Same Day Last Month", PreviousValue,
    "Growth %", DIVIDE(CurrentValue - PreviousValue, PreviousValue)
)
```
