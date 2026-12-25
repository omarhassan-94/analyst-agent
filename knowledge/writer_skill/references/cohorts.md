# Customer cohorts: retention grids, cohort revenue, return windows, time to second order

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## cohort new

Request:
```json
{
 "request": "How many new customers did we get each month from 201811 to 201901?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201811 to 201901",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Cohort Month",
  "New Customers"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20181101 && [@FirstKey] <= 20190131), "Cohort Month", INT([@FirstKey] / 100), "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
GROUPBY(Cohorts, [Cohort Month], "New Customers", SUMX(CURRENTGROUP(), 1))
ORDER BY [Cohort Month]
```

## cohort new

Request:
```json
{
 "request": "How many new customers did we get each month from 201911 to 202001?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201911 to 202001",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Cohort Month",
  "New Customers"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20191101 && [@FirstKey] <= 20200131), "Cohort Month", INT([@FirstKey] / 100), "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
GROUPBY(Cohorts, [Cohort Month], "New Customers", SUMX(CURRENTGROUP(), 1))
ORDER BY [Cohort Month]
```

## cohort retention

Request:
```json
{
 "request": "For each acquisition month (July 2019 to October 2019), how many customers were still ordering 0, 1, 2, 3 months later, and what share of the cohort is that?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201907 to 201910",
  "Exclude CustomerKey -1",
  "Months since first order: 0, 1, 2, 3 (0 = month of first order)",
  "Active = at least one order in that month"
 ],
 "output_columns": [
  "Cohort Month",
  "Months Since First Order",
  "Cohort Size",
  "Active Customers",
  "Retention Rate"
 ],
 "sort": "cohort month, then months since first order"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstMonth", INT(CALCULATE(MIN(Sales[OrderDateKey])) / 100))
    VAR Cohorts = FILTER(Customers, [@FirstMonth] >= 201907 && [@FirstMonth] <= 201910)
    VAR CohortMonths = DISTINCT(SELECTCOLUMNS(Cohorts, "Cohort Month", [@FirstMonth]))
    VAR Grid = GENERATE(CohortMonths, SELECTCOLUMNS(GENERATESERIES(0, 3, 1), "Months Since First Order", [Value]))
    VAR Result = ADDCOLUMNS(Grid, "@Size", COUNTROWS(FILTER(Cohorts, [@FirstMonth] = [Cohort Month])), "@Active", SUMX(FILTER(Cohorts, [@FirstMonth] = [Cohort Month]), VAR Index = INT([Cohort Month] / 100) * 12 + MOD([Cohort Month], 100) - 1 + [Months Since First Order] VAR Target = INT(Index / 12) * 100 + MOD(Index, 12) + 1 RETURN IF(CALCULATE(COUNTROWS(Sales), Sales[OrderDateKey] >= Target * 100 + 1, Sales[OrderDateKey] <= Target * 100 + 31) > 0, 1, 0)))
EVALUATE
SELECTCOLUMNS(Result, "Cohort Month", [Cohort Month], "Months Since First Order", [Months Since First Order], "Cohort Size", [@Size], "Active Customers", [@Active], "Retention Rate", DIVIDE([@Active], [@Size]))
ORDER BY [Cohort Month], [Months Since First Order]
```

## cohort retention

Request:
```json
{
 "request": "For each acquisition month (January 2019 to February 2019), how many customers were still ordering 0, 3, 6, 9 months later, and what share of the cohort is that?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201901 to 201902",
  "Exclude CustomerKey -1",
  "Months since first order: 0, 3, 6, 9 (0 = month of first order)",
  "Active = at least one order in that month"
 ],
 "output_columns": [
  "Cohort Month",
  "Months Since First Order",
  "Cohort Size",
  "Active Customers",
  "Retention Rate"
 ],
 "sort": "cohort month, then months since first order"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstMonth", INT(CALCULATE(MIN(Sales[OrderDateKey])) / 100))
    VAR Cohorts = FILTER(Customers, [@FirstMonth] >= 201901 && [@FirstMonth] <= 201902)
    VAR CohortMonths = DISTINCT(SELECTCOLUMNS(Cohorts, "Cohort Month", [@FirstMonth]))
    VAR Grid = GENERATE(CohortMonths, SELECTCOLUMNS(GENERATESERIES(0, 9, 3), "Months Since First Order", [Value]))
    VAR Result = ADDCOLUMNS(Grid, "@Size", COUNTROWS(FILTER(Cohorts, [@FirstMonth] = [Cohort Month])), "@Active", SUMX(FILTER(Cohorts, [@FirstMonth] = [Cohort Month]), VAR Index = INT([Cohort Month] / 100) * 12 + MOD([Cohort Month], 100) - 1 + [Months Since First Order] VAR Target = INT(Index / 12) * 100 + MOD(Index, 12) + 1 RETURN IF(CALCULATE(COUNTROWS(Sales), Sales[OrderDateKey] >= Target * 100 + 1, Sales[OrderDateKey] <= Target * 100 + 31) > 0, 1, 0)))
EVALUATE
SELECTCOLUMNS(Result, "Cohort Month", [Cohort Month], "Months Since First Order", [Months Since First Order], "Cohort Size", [@Size], "Active Customers", [@Active], "Retention Rate", DIVIDE([@Active], [@Size]))
ORDER BY [Cohort Month], [Months Since First Order]
```

## cohort revenue

Request:
```json
{
 "request": "For customers first acquired May 2020 to June 2020, show cohort size, total sales to date and sales per customer.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 202005 to 202006",
  "Exclude CustomerKey -1",
  "All sales to date"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Cohort Sales",
  "Sales per Customer"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20200501 && [@FirstKey] <= 20200631)
    VAR Revenue = ADDCOLUMNS(Cohorts, "@Sales", CALCULATE(SUM(Sales[Sales Amount])))
    VAR Lines = SELECTCOLUMNS(Revenue, "Cohort Month", INT([@FirstKey] / 100), "Customer Sales", [@Sales])
EVALUATE
ADDCOLUMNS(
    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Cohort Sales", SUMX(CURRENTGROUP(), [Customer Sales])),
    "Sales per Customer", DIVIDE([Cohort Sales], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort revenue

Request:
```json
{
 "request": "What revenue did each acquisition cohort (March 2020 to June 2020) generate in total, and how much per customer?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[Sales Amount]",
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 202003 to 202006",
  "Exclude CustomerKey -1",
  "All sales to date"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Cohort Sales",
  "Sales per Customer"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20200301 && [@FirstKey] <= 20200631)
    VAR Revenue = ADDCOLUMNS(Cohorts, "@Sales", CALCULATE(SUM(Sales[Sales Amount])))
    VAR Lines = SELECTCOLUMNS(Revenue, "Cohort Month", INT([@FirstKey] / 100), "Customer Sales", [@Sales])
EVALUATE
ADDCOLUMNS(
    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Cohort Sales", SUMX(CURRENTGROUP(), [Customer Sales])),
    "Sales per Customer", DIVIDE([Cohort Sales], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort segment

Request:
```json
{
 "request": "For customers first acquired November 2018, compare return rates by country within each cohort month.",
 "tables": [
  "Sales",
  "Customer"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]",
  "Customer[Country-Region]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201811 to 201811",
  "Exclude CustomerKey -1",
  "Segment = customer country",
  "Returned = any order in a later month"
 ],
 "output_columns": [
  "Cohort Month",
  "Segment",
  "Cohort Size",
  "Returned Customers",
  "Return Rate"
 ],
 "sort": "cohort month, then segment"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(SUMMARIZE(CALCULATETABLE(Sales, Sales[CustomerKey] <> -1), Sales[CustomerKey], Customer[Country-Region]), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20181101 && [@FirstKey] <= 20181131), "Cohort Month", INT([@FirstKey] / 100), "Segment", Customer[Country-Region], "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Cohorts, [Cohort Month], [Segment], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])
)
ORDER BY [Cohort Month], [Segment]
```

## cohort segment

Request:
```json
{
 "request": "Break the July 2018 cohorts down by customer country and give cohort size and share who ordered again in a later month.",
 "tables": [
  "Sales",
  "Customer"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]",
  "Customer[Country-Region]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201807 to 201807",
  "Exclude CustomerKey -1",
  "Segment = customer country",
  "Returned = any order in a later month"
 ],
 "output_columns": [
  "Cohort Month",
  "Segment",
  "Cohort Size",
  "Returned Customers",
  "Return Rate"
 ],
 "sort": "cohort month, then segment"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(SUMMARIZE(CALCULATETABLE(Sales, Sales[CustomerKey] <> -1), Sales[CustomerKey], Customer[Country-Region]), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20180701 && [@FirstKey] <= 20180731), "Cohort Month", INT([@FirstKey] / 100), "Segment", Customer[Country-Region], "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Cohorts, [Cohort Month], [Segment], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])
)
ORDER BY [Cohort Month], [Segment]
```

## cohort window

Request:
```json
{
 "request": "For each acquisition month (July 2019), how many customers came back within 90 days, and what is the rate?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201907 to 201907",
  "Exclude CustomerKey -1",
  "Returned = an order on a later day, up to 90 days after the first order day"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Returned Within 90 Days",
  "Return Rate"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20190701 && [@FirstKey] <= 20190731)
    VAR Flagged = ADDCOLUMNS(Cohorts, "@Back", VAR FirstKey = [@FirstKey] VAR Cutoff = DATE(INT(FirstKey / 10000), MOD(INT(FirstKey / 100), 100), MOD(FirstKey, 100)) + 90 VAR CutoffKey = YEAR(Cutoff) * 10000 + MONTH(Cutoff) * 100 + DAY(Cutoff) RETURN IF(CALCULATE(COUNTROWS(Sales), Sales[OrderDateKey] > FirstKey, Sales[OrderDateKey] <= CutoffKey) > 0, 1, 0))
    VAR Lines = SELECTCOLUMNS(Flagged, "Cohort Month", INT([@FirstKey] / 100), "Returned", [@Back])
EVALUATE
ADDCOLUMNS(
    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Within 90 Days", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Within 90 Days], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort window

Request:
```json
{
 "request": "For each acquisition month (January 2019 to April 2019), how many customers came back within 90 days, and what is the rate?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201901 to 201904",
  "Exclude CustomerKey -1",
  "Returned = an order on a later day, up to 90 days after the first order day"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Returned Within 90 Days",
  "Return Rate"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20190101 && [@FirstKey] <= 20190431)
    VAR Flagged = ADDCOLUMNS(Cohorts, "@Back", VAR FirstKey = [@FirstKey] VAR Cutoff = DATE(INT(FirstKey / 10000), MOD(INT(FirstKey / 100), 100), MOD(FirstKey, 100)) + 90 VAR CutoffKey = YEAR(Cutoff) * 10000 + MONTH(Cutoff) * 100 + DAY(Cutoff) RETURN IF(CALCULATE(COUNTROWS(Sales), Sales[OrderDateKey] > FirstKey, Sales[OrderDateKey] <= CutoffKey) > 0, 1, 0))
    VAR Lines = SELECTCOLUMNS(Flagged, "Cohort Month", INT([@FirstKey] / 100), "Returned", [@Back])
EVALUATE
ADDCOLUMNS(
    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Within 90 Days", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Within 90 Days], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort return

Request:
```json
{
 "request": "For customers who first bought between 201807 and 201809, what share of each monthly cohort came back later?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201807 to 201809",
  "Exclude CustomerKey -1",
  "Returned = any order in a later month"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Returned Customers",
  "Return Rate"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20180701 && [@FirstKey] <= 20180930), "Cohort Month", INT([@FirstKey] / 100), "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Cohorts, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort return

Request:
```json
{
 "request": "Build monthly acquisition cohorts from 201911 to 202005 and show their return rate.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201911 to 202005",
  "Exclude CustomerKey -1",
  "Returned = any order in a later month"
 ],
 "output_columns": [
  "Cohort Month",
  "Cohort Size",
  "Returned Customers",
  "Return Rate"
 ],
 "sort": "by month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])), "@LastKey", CALCULATE(MAX(Sales[OrderDateKey])))
    VAR Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= 20191101 && [@FirstKey] <= 20200531), "Cohort Month", INT([@FirstKey] / 100), "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Cohorts, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),
    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])
)
ORDER BY [Cohort Month]
```

## cohort interval

Request:
```json
{
 "request": "For customers acquired August 2017, how many days pass before their second order? Give the average and median per cohort.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201708 to 201708",
  "Exclude CustomerKey -1",
  "Second order = first order on a later day",
  "Only customers who ordered again by the end of the data"
 ],
 "output_columns": [
  "Cohort Month",
  "Repeat Customers",
  "Average Days to Repeat",
  "Median Days to Repeat"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20170801 && [@FirstKey] <= 20170831)
    VAR Repeat = ADDCOLUMNS(Cohorts, "@SecondKey", VAR FirstKey = [@FirstKey] RETURN CALCULATE(MIN(Sales[OrderDateKey]), Sales[OrderDateKey] > FirstKey))
    VAR Gaps = SELECTCOLUMNS(FILTER(Repeat, NOT ISBLANK([@SecondKey])), "Gap Month", INT([@FirstKey] / 100), "Days to Repeat", DATEDIFF(DATE(INT([@FirstKey] / 10000), MOD(INT([@FirstKey] / 100), 100), MOD([@FirstKey], 100)), DATE(INT([@SecondKey] / 10000), MOD(INT([@SecondKey] / 100), 100), MOD([@SecondKey], 100)), DAY))
    VAR CohortMonths = DISTINCT(SELECTCOLUMNS(Gaps, "Cohort Month", [Gap Month]))
EVALUATE
ADDCOLUMNS(
    CohortMonths,
    "Repeat Customers", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN COUNTROWS(Mine),
    "Average Days to Repeat", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN AVERAGEX(Mine, [Days to Repeat]),
    "Median Days to Repeat", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN MEDIANX(Mine, [Days to Repeat])
)
ORDER BY [Cohort Month]
```

## cohort interval

Request:
```json
{
 "request": "For customers acquired April 2018 to June 2018, how many days pass before their second order? Give the average and median per cohort.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "First order month from 201804 to 201806",
  "Exclude CustomerKey -1",
  "Second order = first order on a later day",
  "Only customers who ordered again by the end of the data"
 ],
 "output_columns": [
  "Cohort Month",
  "Repeat Customers",
  "Average Days to Repeat",
  "Median Days to Repeat"
 ],
 "sort": "by cohort month"
}
```

Query:
```dax
DEFINE
    VAR Customers = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@FirstKey", CALCULATE(MIN(Sales[OrderDateKey])))
    VAR Cohorts = FILTER(Customers, [@FirstKey] >= 20180401 && [@FirstKey] <= 20180631)
    VAR Repeat = ADDCOLUMNS(Cohorts, "@SecondKey", VAR FirstKey = [@FirstKey] RETURN CALCULATE(MIN(Sales[OrderDateKey]), Sales[OrderDateKey] > FirstKey))
    VAR Gaps = SELECTCOLUMNS(FILTER(Repeat, NOT ISBLANK([@SecondKey])), "Gap Month", INT([@FirstKey] / 100), "Days to Repeat", DATEDIFF(DATE(INT([@FirstKey] / 10000), MOD(INT([@FirstKey] / 100), 100), MOD([@FirstKey], 100)), DATE(INT([@SecondKey] / 10000), MOD(INT([@SecondKey] / 100), 100), MOD([@SecondKey], 100)), DAY))
    VAR CohortMonths = DISTINCT(SELECTCOLUMNS(Gaps, "Cohort Month", [Gap Month]))
EVALUATE
ADDCOLUMNS(
    CohortMonths,
    "Repeat Customers", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN COUNTROWS(Mine),
    "Average Days to Repeat", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN AVERAGEX(Mine, [Days to Repeat]),
    "Median Days to Repeat", VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN MEDIANX(Mine, [Days to Repeat])
)
ORDER BY [Cohort Month]
```

## repeat customers

Request:
```json
{
 "request": "What is our repeat customer count and rate for Blue products?",
 "tables": [
  "Sales",
  "Sales Order",
  "Product"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales Order[Sales Order]",
  "Product[Color]"
 ],
 "measures": [],
 "filters": [
  "Product color = Blue",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Repeat Customers",
  "Repeat Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Order Count] = DISTINCTCOUNT('Sales Order'[Sales Order])
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Blue" }, 'Product'[Color])), "@Orders", CALCULATE([Order Count], TREATAS({ "Blue" }, 'Product'[Color])))
EVALUATE
ROW(
    "Repeat Customers", COUNTROWS(FILTER(PerCustomer, [@Orders] > 1)),
    "Repeat Share", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@Orders] > 1)), COUNTROWS(PerCustomer))
)
```

## repeat customers

Request:
```json
{
 "request": "How many customers ordered more than once for Gloves, and what share is that?",
 "tables": [
  "Sales",
  "Sales Order",
  "Product"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales Order[Sales Order]",
  "Product[Subcategory]"
 ],
 "measures": [],
 "filters": [
  "Subcategory = Gloves",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Repeat Customers",
  "Repeat Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Order Count] = DISTINCTCOUNT('Sales Order'[Sales Order])
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Gloves" }, 'Product'[Subcategory])), "@Orders", CALCULATE([Order Count], TREATAS({ "Gloves" }, 'Product'[Subcategory])))
EVALUATE
ROW(
    "Repeat Customers", COUNTROWS(FILTER(PerCustomer, [@Orders] > 1)),
    "Repeat Share", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@Orders] > 1)), COUNTROWS(PerCustomer))
)
```

## repeat by first year

Request:
```json
{
 "request": "Group customers by the fiscal year of their first order and show how many placed 2 or more orders.",
 "tables": [
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "First order = the customer's earliest OrderDateKey",
  "Repeat customer = 2 or more distinct orders",
  "Fiscal year starts 1 July"
 ],
 "output_columns": [
  "First Order FY",
  "Customers",
  "Repeat Customers",
  "Repeat Rate"
 ],
 "sort": "First Order FY"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@First", CALCULATE(MIN(Sales[OrderDateKey])), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
    VAR Tagged = ADDCOLUMNS(PerCustomer, "First Order FY", "FY" & (INT([@First] / 10000) + IF(MOD(INT([@First] / 100), 100) >= 7, 1, 0)))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Tagged, [First Order FY], "Customers", SUMX(CURRENTGROUP(), 1), "Repeat Customers", SUMX(CURRENTGROUP(), IF([@Orders] >= 2, 1, 0))),
    "Repeat Rate", DIVIDE([Repeat Customers], [Customers])
)
ORDER BY [First Order FY]
```

## second order by country

Request:
```json
{
 "request": "For each customer country, how many customers ordered at least twice and what is the repeat rate?",
 "tables": [
  "Sales",
  "Customer",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Customer[Country-Region]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "Repeat customer = 2 or more distinct orders",
  "Group by Country-Region"
 ],
 "output_columns": [
  "Country-Region",
  "Customers",
  "Repeat Customers",
  "Repeat Rate"
 ],
 "sort": "Repeat Rate descending"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(SUMMARIZE(Sales, Sales[CustomerKey], Customer[Country-Region]), Sales[CustomerKey] <> -1), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
EVALUATE
ADDCOLUMNS(
    GROUPBY(PerCustomer, Customer[Country-Region], "Customers", SUMX(CURRENTGROUP(), 1), "Repeat Customers", SUMX(CURRENTGROUP(), IF([@Orders] >= 2, 1, 0))),
    "Repeat Rate", DIVIDE([Repeat Customers], [Customers])
)
ORDER BY [Repeat Rate] DESC
```
