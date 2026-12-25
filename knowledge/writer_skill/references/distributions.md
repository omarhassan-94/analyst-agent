# Orders per customer, price bands, units per order, concentration and top-share questions

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## orders per customer

Request:
```json
{
 "request": "Show the distribution of customers by number of orders (grouping 3 and above).",
 "tables": [
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Group orders per customer: 1 to 2, then 3 or more",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Orders per Customer",
  "Customers"
 ],
 "sort": "by orders per customer"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
EVALUATE
GROUPBY(
    ADDCOLUMNS(PerCustomer, "Orders per Customer", MIN([@Orders], 3)),
    [Orders per Customer],
    "Customers", SUMX(CURRENTGROUP(), 1)
)
ORDER BY [Orders per Customer]
```

## orders per customer

Request:
```json
{
 "request": "How many customers placed 1, 2, 3 and so on up to 4 or more orders?",
 "tables": [
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Group orders per customer: 1 to 3, then 4 or more",
  "Exclude CustomerKey -1"
 ],
 "output_columns": [
  "Orders per Customer",
  "Customers"
 ],
 "sort": "by orders per customer"
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Orders", CALCULATE(DISTINCTCOUNT('Sales Order'[Sales Order])))
EVALUATE
GROUPBY(
    ADDCOLUMNS(PerCustomer, "Orders per Customer", MIN([@Orders], 4)),
    [Orders per Customer],
    "Customers", SUMX(CURRENTGROUP(), 1)
)
ORDER BY [Orders per Customer]
```

## price bands

Request:
```json
{
 "request": "Break down units and sales by list price band (25 and 500 as the limits).",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[List Price]",
  "Sales[Sales Amount]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Price band by list price: under 25; 25 to under 500; 500 or more"
 ],
 "output_columns": [
  "List Price Band",
  "Units Sold",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    VAR PerPrice = ADDCOLUMNS(VALUES('Product'[List Price]), "@Units", CALCULATE(SUM(Sales[Order Quantity])), "@Sales", CALCULATE(SUM(Sales[Sales Amount])), "List Price Band", SWITCH(TRUE(), 'Product'[List Price] < 25, "Under 25", 'Product'[List Price] < 500, "25 to 500", "500 or more"))
EVALUATE
FILTER(
    GROUPBY(
        PerPrice,
        [List Price Band],
        "Units Sold", SUMX(CURRENTGROUP(), [@Units]),
        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])
    ),
    [Units Sold] > 0
)
ORDER BY [Total Sales] DESC
```

## price bands

Request:
```json
{
 "request": "How many units and how much sales come from products priced under 50, 50 to 500, and 500 or more?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[List Price]",
  "Sales[Sales Amount]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Price band by list price: under 50; 50 to under 500; 500 or more"
 ],
 "output_columns": [
  "List Price Band",
  "Units Sold",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    VAR PerPrice = ADDCOLUMNS(VALUES('Product'[List Price]), "@Units", CALCULATE(SUM(Sales[Order Quantity])), "@Sales", CALCULATE(SUM(Sales[Sales Amount])), "List Price Band", SWITCH(TRUE(), 'Product'[List Price] < 50, "Under 50", 'Product'[List Price] < 500, "50 to 500", "500 or more"))
EVALUATE
FILTER(
    GROUPBY(
        PerPrice,
        [List Price Band],
        "Units Sold", SUMX(CURRENTGROUP(), [@Units]),
        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])
    ),
    [Units Sold] > 0
)
ORDER BY [Total Sales] DESC
```

## units per order

Request:
```json
{
 "request": "Show units per order for each product category, highest first.",
 "tables": [
  "Product",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Order Quantity]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Units per order = units sold divided by number of orders",
  "Group by Category"
 ],
 "output_columns": [
  "Category",
  "Units Sold",
  "Orders",
  "Units per Order"
 ],
 "sort": "Units per Order descending"
}
```

Query:
```dax
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Units Sold", SUM(Sales[Order Quantity]),
    "Orders", DISTINCTCOUNT('Sales Order'[Sales Order]),
    "Units per Order", DIVIDE(SUM(Sales[Order Quantity]), DISTINCTCOUNT('Sales Order'[Sales Order]))
)
ORDER BY [Units per Order] DESC
```

## units per order

Request:
```json
{
 "request": "How many units are in an average order, by fiscal year?",
 "tables": [
  "Date",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[Order Quantity]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [
  "Units per order = units sold divided by number of orders",
  "Group by Fiscal Year"
 ],
 "output_columns": [
  "Fiscal Year",
  "Units Sold",
  "Orders",
  "Units per Order"
 ],
 "sort": "Units per Order descending"
}
```

Query:
```dax
EVALUATE
SUMMARIZECOLUMNS(
    'Date'[Fiscal Year],
    "Units Sold", SUM(Sales[Order Quantity]),
    "Orders", DISTINCTCOUNT('Sales Order'[Sales Order]),
    "Units per Order", DIVIDE(SUM(Sales[Order Quantity]), DISTINCTCOUNT('Sales Order'[Sales Order]))
)
ORDER BY [Units per Order] DESC
```

## order stats

Request:
```json
{
 "request": "What are the average and largest order values by product category?",
 "tables": [
  "Product",
  "Sales",
  "Sales Order"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Category",
  "Average Order Value",
  "Largest Order"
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
    "Average Order Value", AVERAGEX(ADDCOLUMNS(VALUES('Sales Order'[Sales Order]), "@Sales", [Total Sales]), [@Sales]),
    "Largest Order", MAXX(ADDCOLUMNS(VALUES('Sales Order'[Sales Order]), "@Sales", [Total Sales]), [@Sales])
)
ORDER BY 'Product'[Category]
```

## order stats

Request:
```json
{
 "request": "What are the average and largest order values by sales channel?",
 "tables": [
  "Sales Order",
  "Sales"
 ],
 "columns": [
  "Sales Order[Channel]",
  "Sales[Sales Amount]",
  "Sales Order[Sales Order]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Channel",
  "Average Order Value",
  "Largest Order"
 ],
 "sort": "by sales channel"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Sales Order'[Channel],
    "Average Order Value", AVERAGEX(ADDCOLUMNS(VALUES('Sales Order'[Sales Order]), "@Sales", [Total Sales]), [@Sales]),
    "Largest Order", MAXX(ADDCOLUMNS(VALUES('Sales Order'[Sales Order]), "@Sales", [Total Sales]), [@Sales])
)
ORDER BY 'Sales Order'[Channel]
```

## revenue per customer

Request:
```json
{
 "request": "Show revenue per customer for each fiscal year, highest first.",
 "tables": [
  "Date",
  "Sales"
 ],
 "columns": [
  "Date[Fiscal Year]",
  "Sales[Sales Amount]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "Sales per customer = total sales divided by distinct customers",
  "Group by Fiscal Year"
 ],
 "output_columns": [
  "Fiscal Year",
  "Total Sales",
  "Customers",
  "Sales per Customer"
 ],
 "sort": "Sales per Customer descending"
}
```

Query:
```dax
EVALUATE
CALCULATETABLE(
    SUMMARIZECOLUMNS(
        'Date'[Fiscal Year],
        "Total Sales", SUM(Sales[Sales Amount]),
        "Customers", DISTINCTCOUNT(Sales[CustomerKey]),
        "Sales per Customer", DIVIDE(SUM(Sales[Sales Amount]), DISTINCTCOUNT(Sales[CustomerKey]))
    ),
    Sales[CustomerKey] <> -1
)
ORDER BY [Sales per Customer] DESC
```

## revenue per customer

Request:
```json
{
 "request": "Show revenue per customer for each product category, highest first.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]",
  "Sales[CustomerKey]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "Sales per customer = total sales divided by distinct customers",
  "Group by Category"
 ],
 "output_columns": [
  "Category",
  "Total Sales",
  "Customers",
  "Sales per Customer"
 ],
 "sort": "Sales per Customer descending"
}
```

Query:
```dax
EVALUATE
CALCULATETABLE(
    SUMMARIZECOLUMNS(
        'Product'[Category],
        "Total Sales", SUM(Sales[Sales Amount]),
        "Customers", DISTINCTCOUNT(Sales[CustomerKey]),
        "Sales per Customer", DIVIDE(SUM(Sales[Sales Amount]), DISTINCTCOUNT(Sales[CustomerKey]))
    ),
    Sales[CustomerKey] <> -1
)
ORDER BY [Sales per Customer] DESC
```

## concentration

Request:
```json
{
 "request": "What number of top product values is needed to reach 80 percent of sales?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Cumulative share = 80%"
 ],
 "output_columns": [
  "Items Needed",
  "All Items"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR Items = FILTER(CALCULATETABLE(ADDCOLUMNS(VALUES('Product'[Product]), "@Sales", [Total Sales])), NOT ISBLANK([@Sales]))
    VAR GrandTotal = SUMX(Items, [@Sales])
    VAR Ranked = ADDCOLUMNS(Items, "@Before", VAR Mine = [@Sales] RETURN SUMX(FILTER(Items, [@Sales] > Mine), [@Sales]))
EVALUATE
ROW(
    "Items Needed", COUNTROWS(FILTER(Ranked, [@Before] < 0.8 * GrandTotal)),
    "All Items", COUNTROWS(Items)
)
```

## concentration

Request:
```json
{
 "request": "What number of top product values is needed to reach 50 percent of sales?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Cumulative share = 50%"
 ],
 "output_columns": [
  "Items Needed",
  "All Items"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR Items = FILTER(CALCULATETABLE(ADDCOLUMNS(VALUES('Product'[Product]), "@Sales", [Total Sales])), NOT ISBLANK([@Sales]))
    VAR GrandTotal = SUMX(Items, [@Sales])
    VAR Ranked = ADDCOLUMNS(Items, "@Before", VAR Mine = [@Sales] RETURN SUMX(FILTER(Items, [@Sales] > Mine), [@Sales]))
EVALUATE
ROW(
    "Items Needed", COUNTROWS(FILTER(Ranked, [@Before] < 0.5 * GrandTotal)),
    "All Items", COUNTROWS(Items)
)
```

## top share

Request:
```json
{
 "request": "What share of customer sales comes from the top 10% of customers?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "Top 10% of customers = the first 10% by total sales, rounded up to whole customers"
 ],
 "output_columns": [
  "Top Customers",
  "Top Customers Sales",
  "Share of Sales"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Sales", CALCULATE(SUM(Sales[Sales Amount])))
    VAR KeepCount = ROUNDUP(DIVIDE(COUNTROWS(PerCustomer) * 10, 100), 0)
    VAR TopCustomers = TOPN(KeepCount, PerCustomer, [@Sales], DESC)
EVALUATE
ROW(
    "Top Customers", COUNTROWS(TopCustomers),
    "Top Customers Sales", SUMX(TopCustomers, [@Sales]),
    "Share of Sales", DIVIDE(SUMX(TopCustomers, [@Sales]), SUMX(PerCustomer, [@Sales]))
)
```

## top share

Request:
```json
{
 "request": "What share of customer sales comes from the top 20% of customers?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[CustomerKey]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Exclude CustomerKey -1",
  "Top 20% of customers = the first 20% by total sales, rounded up to whole customers"
 ],
 "output_columns": [
  "Top Customers",
  "Top Customers Sales",
  "Share of Sales"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]), Sales[CustomerKey] <> -1), "@Sales", CALCULATE(SUM(Sales[Sales Amount])))
    VAR KeepCount = ROUNDUP(DIVIDE(COUNTROWS(PerCustomer) * 20, 100), 0)
    VAR TopCustomers = TOPN(KeepCount, PerCustomer, [@Sales], DESC)
EVALUATE
ROW(
    "Top Customers", COUNTROWS(TopCustomers),
    "Top Customers Sales", SUMX(TopCustomers, [@Sales]),
    "Share of Sales", DIVIDE(SUMX(TopCustomers, [@Sales]), SUMX(PerCustomer, [@Sales]))
)
```

## products to share

Request:
```json
{
 "request": "How many products does it take to reach 70% of sales for Bikes?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Rank products by total sales descending",
  "A product counts if the sales of the products ranked above it are below 70% of the total",
  "Product category = Bikes"
 ],
 "output_columns": [
  "Products Needed",
  "Total Products"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = FILTER(ADDCOLUMNS(CALCULATETABLE(VALUES('Product'[Product]), TREATAS({ "Bikes" }, 'Product'[Category])), "@Sales", CALCULATE(SUM(Sales[Sales Amount]), TREATAS({ "Bikes" }, 'Product'[Category]))), [@Sales] > 0)
    VAR TotalSales = SUMX(PerProduct, [@Sales])
    VAR Ranked = ADDCOLUMNS(PerProduct, "@Before", VAR s = [@Sales] RETURN DIVIDE(SUMX(FILTER(PerProduct, [@Sales] > s), [@Sales]), TotalSales))
EVALUATE
ROW(
    "Products Needed", COUNTROWS(FILTER(Ranked, [@Before] < 0.7)),
    "Total Products", COUNTROWS(Ranked)
)
```

## products to share

Request:
```json
{
 "request": "How many products does it take to reach 90% of sales for Bikes?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Sales Amount]",
  "Product[Category]"
 ],
 "measures": [],
 "filters": [
  "Rank products by total sales descending",
  "A product counts if the sales of the products ranked above it are below 90% of the total",
  "Product category = Bikes"
 ],
 "output_columns": [
  "Products Needed",
  "Total Products"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = FILTER(ADDCOLUMNS(CALCULATETABLE(VALUES('Product'[Product]), TREATAS({ "Bikes" }, 'Product'[Category])), "@Sales", CALCULATE(SUM(Sales[Sales Amount]), TREATAS({ "Bikes" }, 'Product'[Category]))), [@Sales] > 0)
    VAR TotalSales = SUMX(PerProduct, [@Sales])
    VAR Ranked = ADDCOLUMNS(PerProduct, "@Before", VAR s = [@Sales] RETURN DIVIDE(SUMX(FILTER(PerProduct, [@Sales] > s), [@Sales]), TotalSales))
EVALUATE
ROW(
    "Products Needed", COUNTROWS(FILTER(Ranked, [@Before] < 0.9)),
    "Total Products", COUNTROWS(Ranked)
)
```
