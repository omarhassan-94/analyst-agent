# Monthly series with previous month or year, rolling averages, months against the average

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## series prev month

Request:
```json
{
 "request": "Show monthly units sold from 2019-07-01 to 2019-09-30 with month-over-month growth.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-07-01 to 2019-09-30",
  "Previous = previous month"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold",
  "Previous Month",
  "Growth %"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2019,7,1), DATE(2019,9,30)),
    "Units Sold", [Units Sold],
    "Previous Month", CALCULATE([Units Sold], DATEADD('Date'[Date], -1, MONTH), REMOVEFILTERS('Date')),
    "Growth %",
        VAR PreviousValue = CALCULATE([Units Sold], DATEADD('Date'[Date], -1, MONTH), REMOVEFILTERS('Date'))
        RETURN DIVIDE([Units Sold] - PreviousValue, PreviousValue)
)
ORDER BY 'Date'[MonthKey]
```

## series prev month

Request:
```json
{
 "request": "Show monthly units sold from 2019-03-01 to 2019-08-31 with month-over-month growth.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-03-01 to 2019-08-31",
  "Previous = previous month"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold",
  "Previous Month",
  "Growth %"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2019,3,1), DATE(2019,8,31)),
    "Units Sold", [Units Sold],
    "Previous Month", CALCULATE([Units Sold], DATEADD('Date'[Date], -1, MONTH), REMOVEFILTERS('Date')),
    "Growth %",
        VAR PreviousValue = CALCULATE([Units Sold], DATEADD('Date'[Date], -1, MONTH), REMOVEFILTERS('Date'))
        RETURN DIVIDE([Units Sold] - PreviousValue, PreviousValue)
)
ORDER BY 'Date'[MonthKey]
```

## series prev year

Request:
```json
{
 "request": "For each month between 2018-07-01 and 2019-06-30, compare units sold to the previous year.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2018-07-01 to 2019-06-30",
  "Previous = previous year"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold",
  "Previous Year",
  "Growth %"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2018,7,1), DATE(2019,6,30)),
    "Units Sold", [Units Sold],
    "Previous Year", CALCULATE([Units Sold], DATEADD('Date'[Date], -1, YEAR), REMOVEFILTERS('Date')),
    "Growth %",
        VAR PreviousValue = CALCULATE([Units Sold], DATEADD('Date'[Date], -1, YEAR), REMOVEFILTERS('Date'))
        RETURN DIVIDE([Units Sold] - PreviousValue, PreviousValue)
)
ORDER BY 'Date'[MonthKey]
```

## series prev year

Request:
```json
{
 "request": "For each month between 2019-01-01 and 2019-03-31, compare units sold to the previous year.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-01-01 to 2019-03-31",
  "Previous = previous year"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold",
  "Previous Year",
  "Growth %"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2019,1,1), DATE(2019,3,31)),
    "Units Sold", [Units Sold],
    "Previous Year", CALCULATE([Units Sold], DATEADD('Date'[Date], -1, YEAR), REMOVEFILTERS('Date')),
    "Growth %",
        VAR PreviousValue = CALCULATE([Units Sold], DATEADD('Date'[Date], -1, YEAR), REMOVEFILTERS('Date'))
        RETURN DIVIDE([Units Sold] - PreviousValue, PreviousValue)
)
ORDER BY 'Date'[MonthKey]
```

## series rolling3

Request:
```json
{
 "request": "Smooth sales over 3 months for 2019-04-01 to 2019-09-30, keeping the monthly value too.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-04-01 to 2019-09-30",
  "Window = current month and 2 before"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Total Sales",
  "Rolling 3M Average"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2019,4,1), DATE(2019,9,30)),
    "Total Sales", [Total Sales],
    "Rolling 3M Average", CALCULATE(AVERAGEX(VALUES('Date'[MonthKey]), [Total Sales]), DATESINPERIOD('Date'[Date], MAX('Date'[Date]), -3, MONTH), REMOVEFILTERS('Date'))
)
ORDER BY 'Date'[MonthKey]
```

## series rolling3

Request:
```json
{
 "request": "Smooth sales over 3 months for 2018-05-01 to 2019-04-30, keeping the monthly value too.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2018-05-01 to 2019-04-30",
  "Window = current month and 2 before"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Total Sales",
  "Rolling 3M Average"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2018,5,1), DATE(2019,4,30)),
    "Total Sales", [Total Sales],
    "Rolling 3M Average", CALCULATE(AVERAGEX(VALUES('Date'[MonthKey]), [Total Sales]), DATESINPERIOD('Date'[Date], MAX('Date'[Date]), -3, MONTH), REMOVEFILTERS('Date'))
)
ORDER BY 'Date'[MonthKey]
```

## series rolling6

Request:
```json
{
 "request": "Smooth units sold over 6 months for 2018-06-01 to 2018-11-30, keeping the monthly value too.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2018-06-01 to 2018-11-30",
  "Window = current month and 5 before"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold",
  "Rolling 6M Average"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2018,6,1), DATE(2018,11,30)),
    "Units Sold", [Units Sold],
    "Rolling 6M Average", CALCULATE(AVERAGEX(VALUES('Date'[MonthKey]), [Units Sold]), DATESINPERIOD('Date'[Date], MAX('Date'[Date]), -6, MONTH), REMOVEFILTERS('Date'))
)
ORDER BY 'Date'[MonthKey]
```

## series rolling6

Request:
```json
{
 "request": "Show monthly sales from 2019-06-01 to 2020-05-31 with a 6-month rolling average.",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Date]"
 ],
 "measures": [],
 "filters": [
  "Date from 2019-06-01 to 2020-05-31",
  "Window = current month and 5 before"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Total Sales",
  "Rolling 6M Average"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    DATESBETWEEN('Date'[Date], DATE(2019,6,1), DATE(2020,5,31)),
    "Total Sales", [Total Sales],
    "Rolling 6M Average", CALCULATE(AVERAGEX(VALUES('Date'[MonthKey]), [Total Sales]), DATESINPERIOD('Date'[Date], MAX('Date'[Date]), -6, MONTH), REMOVEFILTERS('Date'))
)
ORDER BY 'Date'[MonthKey]
```

## monthly avg

Request:
```json
{
 "request": "What was the average monthly units sold per subcategory in FY2019?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Subcategory]",
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year = FY2019",
  "Average over months with sales"
 ],
 "output_columns": [
  "Subcategory",
  "Average Monthly Units Sold"
 ],
 "sort": "by subcategory"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Subcategory],
    TREATAS({ "FY2019" }, 'Date'[Fiscal Year]),
    "Average Monthly Units Sold", AVERAGEX(VALUES('Date'[MonthKey]), [Units Sold])
)
ORDER BY 'Product'[Subcategory]
```

## monthly avg

Request:
```json
{
 "request": "Summarize units sold by month, then average it for each sales channel (FY2018).",
 "tables": [
  "Sales Order",
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales Order[Channel]",
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year = FY2018",
  "Average over months with sales"
 ],
 "output_columns": [
  "Channel",
  "Average Monthly Units Sold"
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
    TREATAS({ "FY2018" }, 'Date'[Fiscal Year]),
    "Average Monthly Units Sold", AVERAGEX(VALUES('Date'[MonthKey]), [Units Sold])
)
ORDER BY 'Sales Order'[Channel]
```

## months vs average

Request:
```json
{
 "request": "Which months of FY2018 had units sold above that year's monthly average?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year = FY2018"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR Monthly =
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    TREATAS({ "FY2018" }, 'Date'[Fiscal Year]),
    "Units Sold", [Units Sold]
)
EVALUATE
FILTER(Monthly, [Units Sold] > AVERAGEX(Monthly, [Units Sold]))
ORDER BY 'Date'[MonthKey]
```

## months vs average

Request:
```json
{
 "request": "Which months of FY2018 had units sold below that year's monthly average?",
 "tables": [
  "Sales",
  "Date"
 ],
 "columns": [
  "Sales[Order Quantity]",
  "Date[MonthKey]",
  "Date[Month]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year = FY2018"
 ],
 "output_columns": [
  "MonthKey",
  "Month",
  "Units Sold"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
    VAR Monthly =
SUMMARIZECOLUMNS(
    'Date'[MonthKey],
    'Date'[Month],
    TREATAS({ "FY2018" }, 'Date'[Fiscal Year]),
    "Units Sold", [Units Sold]
)
EVALUATE
FILTER(Monthly, [Units Sold] < AVERAGEX(Monthly, [Units Sold]))
ORDER BY 'Date'[MonthKey]
```
