# Products bought together, recency, VIP customers

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## co purchase pairs

Request:
```json
{
 "request": "Show the top 3 product category combinations that appear together in orders.",
 "tables": [
  "Product",
  "Sales Order",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Pair = two different product category values in the same order",
  "Top 3"
 ],
 "output_columns": [
  "First Category",
  "Second Category",
  "Orders Together"
 ],
 "sort": "Orders Together descending"
}
```

Query:
```dax
DEFINE
    VAR OrderItems = SUMMARIZE(Sales, 'Sales Order'[Sales Order], 'Product'[Category])
    VAR FirstItem = SELECTCOLUMNS(OrderItems, "@Order", 'Sales Order'[Sales Order], "First Category", 'Product'[Category])
    VAR SecondItem = SELECTCOLUMNS(OrderItems, "@Order", 'Sales Order'[Sales Order], "Second Category", 'Product'[Category])
    VAR Together = FILTER(NATURALINNERJOIN(FirstItem, SecondItem), [First Category] < [Second Category])
EVALUATE
TOPN(
    3,
    GROUPBY(Together, [First Category], [Second Category], "Orders Together", SUMX(CURRENTGROUP(), 1)),
    [Orders Together], DESC
)
ORDER BY [Orders Together] DESC
```

## co purchase pairs

Request:
```json
{
 "request": "Show the top 5 product category combinations that appear together in orders.",
 "tables": [
  "Product",
  "Sales Order",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Pair = two different product category values in the same order",
  "Top 5"
 ],
 "output_columns": [
  "First Category",
  "Second Category",
  "Orders Together"
 ],
 "sort": "Orders Together descending"
}
```

Query:
```dax
DEFINE
    VAR OrderItems = SUMMARIZE(Sales, 'Sales Order'[Sales Order], 'Product'[Category])
    VAR FirstItem = SELECTCOLUMNS(OrderItems, "@Order", 'Sales Order'[Sales Order], "First Category", 'Product'[Category])
    VAR SecondItem = SELECTCOLUMNS(OrderItems, "@Order", 'Sales Order'[Sales Order], "Second Category", 'Product'[Category])
    VAR Together = FILTER(NATURALINNERJOIN(FirstItem, SecondItem), [First Category] < [Second Category])
EVALUATE
TOPN(
    5,
    GROUPBY(Together, [First Category], [Second Category], "Orders Together", SUMX(CURRENTGROUP(), 1)),
    [Orders Together], DESC
)
ORDER BY [Orders Together] DESC
```

## companions

Request:
```json
{
 "request": "What else is bought in the orders that contain Bikes? Show the top 3 product category values.",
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
  "Product category of the base orders = Bikes",
  "Companions = other product category values in the same orders",
  "Top 3"
 ],
 "output_columns": [
  "Category",
  "Orders Together",
  "Share of Orders"
 ],
 "sort": "Orders Together descending"
}
```

Query:
```dax
DEFINE
    VAR ItemOrders = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Bikes" }, 'Product'[Category]))
EVALUATE
TOPN(
    3,
    FILTER(ADDCOLUMNS(ADDCOLUMNS(VALUES('Product'[Category]), "Orders Together", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), TREATAS(ItemOrders, 'Sales Order'[Sales Order]))), "Share of Orders", DIVIDE([Orders Together], COUNTROWS(ItemOrders))), 'Product'[Category] <> "Bikes" && NOT ISBLANK([Orders Together])),
    [Orders Together], DESC
)
ORDER BY [Orders Together] DESC
```

## companions

Request:
```json
{
 "request": "What else is bought in the orders that contain Clothing? Show the top 3 product category values.",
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
  "Product category of the base orders = Clothing",
  "Companions = other product category values in the same orders",
  "Top 3"
 ],
 "output_columns": [
  "Category",
  "Orders Together",
  "Share of Orders"
 ],
 "sort": "Orders Together descending"
}
```

Query:
```dax
DEFINE
    VAR ItemOrders = CALCULATETABLE(VALUES('Sales Order'[Sales Order]), TREATAS({ "Clothing" }, 'Product'[Category]))
EVALUATE
TOPN(
    3,
    FILTER(ADDCOLUMNS(ADDCOLUMNS(VALUES('Product'[Category]), "Orders Together", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order]), TREATAS(ItemOrders, 'Sales Order'[Sales Order]))), "Share of Orders", DIVIDE([Orders Together], COUNTROWS(ItemOrders))), 'Product'[Category] <> "Clothing" && NOT ISBLANK([Orders Together])),
    [Orders Together], DESC
)
ORDER BY [Orders Together] DESC
```

## recency bands

Request:
```json
{
 "request": "Group customers by days since their last order as of 2019-03-06 (limits 30, 60, 90) and show the share of each group.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-03-06",
  "Exclude CustomerKey -1",
  "Bands by days since last order: 0 to 30; 31 to 60; 61 to 90; over 90"
 ],
 "output_columns": [
  "Recency Band",
  "Customers",
  "Share of Customers"
 ],
 "sort": "Customers descending"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190306), "@Days", DATEDIFF(DATE(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190306) / 10000), MOD(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190306) / 100), 100), MOD(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190306), 100)), DATE(2019,3,6), DAY))
    VAR Banded = ADDCOLUMNS(PerCustomer, "Recency Band", SWITCH(TRUE(), [@Days] <= 30, "0 to 30 days", [@Days] <= 60, "31 to 60 days", [@Days] <= 90, "61 to 90 days", "over 90 days"))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Banded, [Recency Band], "Customers", SUMX(CURRENTGROUP(), 1)),
    "Share of Customers", DIVIDE([Customers], COUNTROWS(PerCustomer))
)
ORDER BY [Customers] DESC
```

## recency bands

Request:
```json
{
 "request": "Group customers by days since their last order as of 2019-03-08 (limits 30, 60, 90) and show the share of each group.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-03-08",
  "Exclude CustomerKey -1",
  "Bands by days since last order: 0 to 30; 31 to 60; 61 to 90; over 90"
 ],
 "output_columns": [
  "Recency Band",
  "Customers",
  "Share of Customers"
 ],
 "sort": "Customers descending"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190308), "@Days", DATEDIFF(DATE(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190308) / 10000), MOD(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190308) / 100), 100), MOD(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190308), 100)), DATE(2019,3,8), DAY))
    VAR Banded = ADDCOLUMNS(PerCustomer, "Recency Band", SWITCH(TRUE(), [@Days] <= 30, "0 to 30 days", [@Days] <= 60, "31 to 60 days", [@Days] <= 90, "61 to 90 days", "over 90 days"))
EVALUATE
ADDCOLUMNS(
    GROUPBY(Banded, [Recency Band], "Customers", SUMX(CURRENTGROUP(), 1)),
    "Share of Customers", DIVIDE([Customers], COUNTROWS(PerCustomer))
)
ORDER BY [Customers] DESC
```

## recency top

Request:
```json
{
 "request": "As of 2019-08-08, which 5 customers have the most recent last order, and how many days ago was it?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-08-08",
  "Exclude CustomerKey -1",
  "Days since last order = as-of date minus the customer's latest order date up to the as-of date",
  "Top 5, ties by CustomerKey ascending"
 ],
 "output_columns": [
  "CustomerKey",
  "Days Since Last Order"
 ],
 "sort": "Days Since Last Order ascending, then CustomerKey"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190808), "Days Since Last Order", DATEDIFF(DATE(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190808) / 10000), MOD(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190808) / 100), 100), MOD(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190808), 100)), DATE(2019,8,8), DAY))
EVALUATE
TOPN(
    5,
    PerCustomer,
    [Days Since Last Order], ASC,
    Sales[CustomerKey], ASC
)
ORDER BY [Days Since Last Order] ASC, Sales[CustomerKey]
```

## recency top

Request:
```json
{
 "request": "List the 5 customers with the most recent last order up to 2019-07-07, with days since the last order.",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[OrderDateKey]"
 ],
 "measures": [],
 "filters": [
  "As of 2019-07-07",
  "Exclude CustomerKey -1",
  "Days since last order = as-of date minus the customer's latest order date up to the as-of date",
  "Top 5, ties by CustomerKey ascending"
 ],
 "output_columns": [
  "CustomerKey",
  "Days Since Last Order"
 ],
 "sort": "Days Since Last Order ascending, then CustomerKey"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1, Sales[OrderDateKey] <= 20190707), "Days Since Last Order", DATEDIFF(DATE(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190707) / 10000), MOD(INT(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190707) / 100), 100), MOD(CALCULATE(MAX(Sales[OrderDateKey]), Sales[OrderDateKey] <= 20190707), 100)), DATE(2019,7,7), DAY))
EVALUATE
TOPN(
    5,
    PerCustomer,
    [Days Since Last Order], ASC,
    Sales[CustomerKey], ASC
)
ORDER BY [Days Since Last Order] ASC, Sales[CustomerKey]
```

## vip customers

Request:
```json
{
 "request": "How many customers are in the top 20% by spend and have at least 4 orders, and how much of our customer sales do they bring?",
 "tables": [
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[Sales Amount]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "VIP = spend at or above the 80th percentile of customer spend",
  "VIP orders at least 4"
 ],
 "output_columns": [
  "VIP Customers",
  "VIP Sales",
  "Share of Sales"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Sales", CALCULATE(SUM(Sales[Sales Amount])), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
    VAR SpendCut = PERCENTILEX.INC(PerCustomer, [@Sales], 0.8)
    VAR Vip = FILTER(PerCustomer, [@Sales] >= SpendCut && [@Orders] >= 4)
EVALUATE
ROW(
    "VIP Customers", COUNTROWS(Vip),
    "VIP Sales", SUMX(Vip, [@Sales]),
    "Share of Sales", DIVIDE(SUMX(Vip, [@Sales]), SUMX(PerCustomer, [@Sales]))
)
```

## vip customers

Request:
```json
{
 "request": "Define VIPs as the top 10% of customers by sales with 3+ orders: count them and show their sales and share.",
 "tables": [
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[Sales Amount]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "VIP = spend at or above the 90th percentile of customer spend",
  "VIP orders at least 3"
 ],
 "output_columns": [
  "VIP Customers",
  "VIP Sales",
  "Share of Sales"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Sales", CALCULATE(SUM(Sales[Sales Amount])), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
    VAR SpendCut = PERCENTILEX.INC(PerCustomer, [@Sales], 0.9)
    VAR Vip = FILTER(PerCustomer, [@Sales] >= SpendCut && [@Orders] >= 3)
EVALUATE
ROW(
    "VIP Customers", COUNTROWS(Vip),
    "VIP Sales", SUMX(Vip, [@Sales]),
    "Share of Sales", DIVIDE(SUMX(Vip, [@Sales]), SUMX(PerCustomer, [@Sales]))
)
```
