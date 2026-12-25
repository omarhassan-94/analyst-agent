# Active-customer retention, lapsed customers, customers in both groups or only one

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## retention monthly

Request:
```json
{
 "request": "Show month-to-month customer retention from 201909 to 202003.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[MonthKey]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Month from 201909 to 202003",
  "Exclude CustomerKey -1",
  "Active = at least one order in that month",
  "Retained = active in the month and in the following month"
 ],
 "output_columns": [
  "MonthKey",
  "Active Customers",
  "Retained Customers",
  "Retention Rate"
 ],
 "sort": "by month"
}
```

Query:
```dax
EVALUATE
GENERATE(
    FILTER(VALUES('Date'[MonthKey]), 'Date'[MonthKey] >= 201909 && 'Date'[MonthKey] <= 202003),
    VAR m = 'Date'[MonthKey]
    VAR ThisMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1)
    VAR LaterMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), REMOVEFILTERS('Date'), 'Date'[MonthKey] = IF(MOD(m, 100) = 12, m + 89, m + 1), Sales[CustomerKey] <> -1)
    RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))
)
ORDER BY 'Date'[MonthKey]
```

## retention monthly

Request:
```json
{
 "request": "Show month-to-month customer retention from 201807 to 201901.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[MonthKey]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Month from 201807 to 201901",
  "Exclude CustomerKey -1",
  "Active = at least one order in that month",
  "Retained = active in the month and in the following month"
 ],
 "output_columns": [
  "MonthKey",
  "Active Customers",
  "Retained Customers",
  "Retention Rate"
 ],
 "sort": "by month"
}
```

Query:
```dax
EVALUATE
GENERATE(
    FILTER(VALUES('Date'[MonthKey]), 'Date'[MonthKey] >= 201807 && 'Date'[MonthKey] <= 201901),
    VAR m = 'Date'[MonthKey]
    VAR ThisMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1)
    VAR LaterMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), REMOVEFILTERS('Date'), 'Date'[MonthKey] = IF(MOD(m, 100) = 12, m + 89, m + 1), Sales[CustomerKey] <> -1)
    RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))
)
ORDER BY 'Date'[MonthKey]
```

## retention between

Request:
```json
{
 "request": "What is the customer retention from in FY2019 to in FY2020?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2019",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Returning = ordered in both periods"
 ],
 "output_columns": [
  "Base Customers",
  "Returning Customers",
  "Retention Rate"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
EVALUATE
ROW(
    "Base Customers", COUNTROWS(BasePeriod) + 0, "Returning Customers", COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod))
)
```

## retention between

Request:
```json
{
 "request": "Of the customers who bought in FY2018, how many bought again in FY2019, and what share is that?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2018",
  "Later period: Fiscal year = FY2019",
  "Exclude CustomerKey -1",
  "Returning = ordered in both periods"
 ],
 "output_columns": [
  "Base Customers",
  "Returning Customers",
  "Retention Rate"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2018")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
EVALUATE
ROW(
    "Base Customers", COUNTROWS(BasePeriod) + 0, "Returning Customers", COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod))
)
```

## retention by country

Request:
```json
{
 "request": "Show month-to-month retention by customer country, 201711 to 201802.",
 "tables": [
  "Date",
  "Customer",
  "Sales"
 ],
 "columns": [
  "Date[MonthKey]",
  "Customer[Country-Region]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Month from 201711 to 201802",
  "Exclude CustomerKey -1",
  "Active = at least one order in that month",
  "Retained = active in the month and in the following month"
 ],
 "output_columns": [
  "Country-Region",
  "MonthKey",
  "Active Customers",
  "Retained Customers",
  "Retention Rate"
 ],
 "sort": "by Country-Region, then month"
}
```

Query:
```dax
EVALUATE
FILTER(
    GENERATE(
        CROSSJOIN(VALUES(Customer[Country-Region]), FILTER(VALUES('Date'[MonthKey]), 'Date'[MonthKey] >= 201711 && 'Date'[MonthKey] <= 201802)),
        VAR m = 'Date'[MonthKey]
        VAR ThisMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1)
        VAR LaterMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), REMOVEFILTERS('Date'), 'Date'[MonthKey] = IF(MOD(m, 100) = 12, m + 89, m + 1), Sales[CustomerKey] <> -1)
        RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))
    ),
    [Active Customers] > 0
)
ORDER BY Customer[Country-Region], 'Date'[MonthKey]
```

## retention by country

Request:
```json
{
 "request": "For each customer country and month from 201811 to 201905, how many customers ordered and how many ordered again the next month?",
 "tables": [
  "Date",
  "Customer",
  "Sales"
 ],
 "columns": [
  "Date[MonthKey]",
  "Customer[Country-Region]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Month from 201811 to 201905",
  "Exclude CustomerKey -1",
  "Active = at least one order in that month",
  "Retained = active in the month and in the following month"
 ],
 "output_columns": [
  "Country-Region",
  "MonthKey",
  "Active Customers",
  "Retained Customers",
  "Retention Rate"
 ],
 "sort": "by Country-Region, then month"
}
```

Query:
```dax
EVALUATE
FILTER(
    GENERATE(
        CROSSJOIN(VALUES(Customer[Country-Region]), FILTER(VALUES('Date'[MonthKey]), 'Date'[MonthKey] >= 201811 && 'Date'[MonthKey] <= 201905)),
        VAR m = 'Date'[MonthKey]
        VAR ThisMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1)
        VAR LaterMonth = CALCULATETABLE(VALUES(Sales[CustomerKey]), REMOVEFILTERS('Date'), 'Date'[MonthKey] = IF(MOD(m, 100) = 12, m + 89, m + 1), Sales[CustomerKey] <> -1)
        RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))
    ),
    [Active Customers] > 0
)
ORDER BY Customer[Country-Region], 'Date'[MonthKey]
```

## lapsed count

Request:
```json
{
 "request": "How many customers who bought in FY2018 did not buy in FY2020, and what share of them is that?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2018",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period"
 ],
 "output_columns": [
  "Lapsed Customers",
  "Share of Base Customers"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2018")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR Lapsed = EXCEPT(BasePeriod, LaterPeriod)
EVALUATE
ROW(
    "Lapsed Customers", COUNTROWS(Lapsed) + 0,
    "Share of Base Customers", DIVIDE(COUNTROWS(Lapsed), COUNTROWS(BasePeriod))
)
```

## lapsed count

Request:
```json
{
 "request": "How many customers who bought in FY2019 did not buy in FY2020, and what share of them is that?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2019",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period"
 ],
 "output_columns": [
  "Lapsed Customers",
  "Share of Base Customers"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR Lapsed = EXCEPT(BasePeriod, LaterPeriod)
EVALUATE
ROW(
    "Lapsed Customers", COUNTROWS(Lapsed) + 0,
    "Share of Base Customers", DIVIDE(COUNTROWS(Lapsed), COUNTROWS(BasePeriod))
)
```

## lapsed top

Request:
```json
{
 "request": "List the top 5 lost customers (bought in FY2019, nothing in FY2020) by their spend.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2019",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period",
  "Top 5"
 ],
 "output_columns": [
  "CustomerKey",
  "Sales in Base Period"
 ],
 "sort": "Sales in Base Period descending"
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR Lapsed = EXCEPT(BasePeriod, LaterPeriod)
EVALUATE
TOPN(
    5,
    ADDCOLUMNS(Lapsed, "Sales in Base Period", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019")),
    [Sales in Base Period], DESC
)
ORDER BY [Sales in Base Period] DESC
```

## lapsed top

Request:
```json
{
 "request": "List the top 20 lost customers (bought in FY2019, nothing in FY2020) by their spend.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2019",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period",
  "Top 20"
 ],
 "output_columns": [
  "CustomerKey",
  "Sales in Base Period"
 ],
 "sort": "Sales in Base Period descending"
}
```

Query:
```dax
DEFINE
    VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR Lapsed = EXCEPT(BasePeriod, LaterPeriod)
EVALUATE
TOPN(
    20,
    ADDCOLUMNS(Lapsed, "Sales in Base Period", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019")),
    [Sales in Base Period], DESC
)
ORDER BY [Sales in Base Period] DESC
```

## lapsed recent

Request:
```json
{
 "request": "Count the customers with no order in the 90 days up to 2019-05-13, with their share.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-05-13",
  "Lapsed = no order in the last 90 days",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Lapsed Customers",
  "Share of Customers"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190513), "@LastOrder", CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190513))
EVALUATE
ROW(
    "Lapsed Customers", COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= 20190212)) + 0,
    "Share of Customers", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= 20190212)), COUNTROWS(PerCustomer))
)
```

## lapsed recent

Request:
```json
{
 "request": "Count the customers with no order in the 120 days up to 2019-02-15, with their share.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-02-15",
  "Lapsed = no order in the last 120 days",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Lapsed Customers",
  "Share of Customers"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190215), "@LastOrder", CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190215))
EVALUATE
ROW(
    "Lapsed Customers", COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= 20181018)) + 0,
    "Share of Customers", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= 20181018)), COUNTROWS(PerCustomer))
)
```

## lapsed by country

Request:
```json
{
 "request": "Show lost customers by customer country: bought in FY2018, absent in FY2020.",
 "tables": [
  "Customer",
  "Date",
  "Sales"
 ],
 "columns": [
  "Customer[Country-Region]",
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2018",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period"
 ],
 "output_columns": [
  "Country-Region",
  "Base Customers",
  "Lapsed Customers",
  "Lost Share"
 ],
 "sort": "by Country-Region"
}
```

Query:
```dax
EVALUATE
FILTER(
    GENERATE(
        VALUES(Customer[Country-Region]),
        VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2018")
        VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
        RETURN ROW("Base Customers", COUNTROWS(BasePeriod) + 0, "Lapsed Customers", COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, "Lost Share", DIVIDE(COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod)))
    ),
    [Base Customers] > 0
)
ORDER BY Customer[Country-Region]
```

## lapsed by country

Request:
```json
{
 "request": "Show lost customers by customer country: bought in FY2019, absent in FY2020.",
 "tables": [
  "Customer",
  "Date",
  "Sales"
 ],
 "columns": [
  "Customer[Country-Region]",
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Base period: Fiscal year = FY2019",
  "Later period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "Lapsed = ordered in the base period but not in the later period"
 ],
 "output_columns": [
  "Country-Region",
  "Base Customers",
  "Lapsed Customers",
  "Lost Share"
 ],
 "sort": "by Country-Region"
}
```

Query:
```dax
EVALUATE
FILTER(
    GENERATE(
        VALUES(Customer[Country-Region]),
        VAR BasePeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
        VAR LaterPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
        RETURN ROW("Base Customers", COUNTROWS(BasePeriod) + 0, "Lapsed Customers", COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, "Lost Share", DIVIDE(COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod)))
    ),
    [Base Customers] > 0
)
ORDER BY Customer[Country-Region]
```

## both count

Request:
```json
{
 "request": "How many customers bought both in FY2018 and in FY2020?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "First period: Fiscal year = FY2018",
  "Second period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "In both = ordered in both periods"
 ],
 "output_columns": [
  "Customers in Both Periods"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR FirstPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2018")
    VAR SecondPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR InBoth = INTERSECT(FirstPeriod, SecondPeriod)
EVALUATE
ROW(
    "Customers in Both Periods", COUNTROWS(InBoth) + 0
)
```

## both count

Request:
```json
{
 "request": "Count the customers who ordered in FY2019 as well as in FY2020.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "First period: Fiscal year = FY2019",
  "Second period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "In both = ordered in both periods"
 ],
 "output_columns": [
  "Customers in Both Periods"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR FirstPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR SecondPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR InBoth = INTERSECT(FirstPeriod, SecondPeriod)
EVALUATE
ROW(
    "Customers in Both Periods", COUNTROWS(InBoth) + 0
)
```

## both top

Request:
```json
{
 "request": "List the top 5 customers active in FY2018 and in FY2019 by their combined sales.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "First period: Fiscal year = FY2018",
  "Second period: Fiscal year = FY2019",
  "Exclude CustomerKey -1",
  "In both = ordered in both periods",
  "Top 5"
 ],
 "output_columns": [
  "CustomerKey",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    VAR FirstPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2018")
    VAR SecondPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR InBoth = INTERSECT(FirstPeriod, SecondPeriod)
EVALUATE
TOPN(
    5,
    ADDCOLUMNS(InBoth, "Total Sales", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2018") + CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019")),
    [Total Sales], DESC
)
ORDER BY [Total Sales] DESC
```

## both top

Request:
```json
{
 "request": "Which 5 customers who bought both in FY2019 and in FY2020 spent the most across the two periods?",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "First period: Fiscal year = FY2019",
  "Second period: Fiscal year = FY2020",
  "Exclude CustomerKey -1",
  "In both = ordered in both periods",
  "Top 5"
 ],
 "output_columns": [
  "CustomerKey",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    VAR FirstPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2019")
    VAR SecondPeriod = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Date'[Fiscal Year] = "FY2020")
    VAR InBoth = INTERSECT(FirstPeriod, SecondPeriod)
EVALUATE
TOPN(
    5,
    ADDCOLUMNS(InBoth, "Total Sales", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019") + CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2020")),
    [Total Sales], DESC
)
ORDER BY [Total Sales] DESC
```

## both share

Request:
```json
{
 "request": "How many orders include Pumps, and how many of those also include Caps?",
 "tables": [
  "Product",
  "Sales Order"
 ],
 "columns": [
  "Product[Subcategory]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Subcategory A = Pumps",
  "Subcategory B = Caps",
  "Both = the same order contains A and B"
 ],
 "output_columns": [
  "Orders with Pumps",
  "Orders with Pumps and Caps",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR OrdersA = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Pumps" }, 'Product'[Subcategory]))
    VAR OrdersB = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Caps" }, 'Product'[Subcategory]))
EVALUATE
ROW(
    "Orders with Pumps", COUNTROWS(OrdersA),
    "Orders with Pumps and Caps", COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0,
    "Share", DIVIDE(COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0, COUNTROWS(OrdersA))
)
```

## both share

Request:
```json
{
 "request": "How many orders include Bikes, and how many of those also include Clothing?",
 "tables": [
  "Product",
  "Sales Order"
 ],
 "columns": [
  "Product[Category]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Product category A = Bikes",
  "Product category B = Clothing",
  "Both = the same order contains A and B"
 ],
 "output_columns": [
  "Orders with Bikes",
  "Orders with Bikes and Clothing",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR OrdersA = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Bikes" }, 'Product'[Category]))
    VAR OrdersB = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Clothing" }, 'Product'[Category]))
EVALUATE
ROW(
    "Orders with Bikes", COUNTROWS(OrdersA),
    "Orders with Bikes and Clothing", COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0,
    "Share", DIVIDE(COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0, COUNTROWS(OrdersA))
)
```

## both categories

Request:
```json
{
 "request": "How many customers bought Bikes, and how many of them also bought Clothing?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Product category = Bikes",
  "Also product category = Clothing",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Bikes Buyers",
  "Also Bought Clothing",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR FirstBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Bikes" }, 'Product'[Category]))
    VAR SecondBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Clothing" }, 'Product'[Category]))
EVALUATE
ROW(
    "Bikes Buyers", COUNTROWS(FirstBuyers) + 0,
    "Also Bought Clothing", COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)) + 0,
    "Share", DIVIDE(COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)), COUNTROWS(FirstBuyers))
)
```

## both categories

Request:
```json
{
 "request": "How many customers bought Clothing, and how many of them also bought Bikes?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Product category = Clothing",
  "Also product category = Bikes",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Clothing Buyers",
  "Also Bought Bikes",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR FirstBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Clothing" }, 'Product'[Category]))
    VAR SecondBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Bikes" }, 'Product'[Category]))
EVALUATE
ROW(
    "Clothing Buyers", COUNTROWS(FirstBuyers) + 0,
    "Also Bought Bikes", COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)) + 0,
    "Share", DIVIDE(COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)), COUNTROWS(FirstBuyers))
)
```

## only category

Request:
```json
{
 "request": "How many customers bought Bikes, and how many of them bought nothing else?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Product category = Bikes",
  "Only = no purchase outside Bikes",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Bikes Buyers",
  "Only Bikes",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR CategoryBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Bikes" }, 'Product'[Category]))
    VAR OtherBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Product'[Category] <> "Bikes")
EVALUATE
ROW(
    "Bikes Buyers", COUNTROWS(CategoryBuyers) + 0,
    "Only Bikes", COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)) + 0,
    "Share", DIVIDE(COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)), COUNTROWS(CategoryBuyers))
)
```

## only category

Request:
```json
{
 "request": "Of the Clothing buyers, which share only ever bought Clothing? Give the counts too.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Product category = Clothing",
  "Only = no purchase outside Clothing",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Clothing Buyers",
  "Only Clothing",
  "Share"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR CategoryBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, TREATAS({ "Clothing" }, 'Product'[Category]))
    VAR OtherBuyers = CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, 'Product'[Category] <> "Clothing")
EVALUATE
ROW(
    "Clothing Buyers", COUNTROWS(CategoryBuyers) + 0,
    "Only Clothing", COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)) + 0,
    "Share", DIVIDE(COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)), COUNTROWS(CategoryBuyers))
)
```
