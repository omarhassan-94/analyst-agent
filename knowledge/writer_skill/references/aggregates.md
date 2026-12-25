# Totals, lookups, group-bys, top N, shares and thresholds

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## total

Request:
```json
{
 "request": "I need one figure set: order lines.",
 "tables": [
  "Sales"
 ],
 "columns": [],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Order Lines"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Order Lines] = COUNTROWS(Sales)
EVALUATE
ROW(
    "Order Lines", [Order Lines]
)
```

## total

Request:
```json
{
 "request": "What were total sales?",
 "tables": [
  "Sales"
 ],
 "columns": [
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Total Sales"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
ROW(
    "Total Sales", [Total Sales]
)
```

## lookup

Request:
```json
{
 "request": "Look up SKU BC-M005 and give me its color.",
 "tables": [
  "Product"
 ],
 "columns": [
  "Product[SKU]",
  "Product[Product]",
  "Product[Color]"
 ],
 "measures": [],
 "filters": [
  "SKU = BC-M005"
 ],
 "output_columns": [
  "Product",
  "Color"
 ],
 "sort": null
}
```

Query:
```dax
EVALUATE
SELECTCOLUMNS(
    FILTER('Product', 'Product'[SKU] = "BC-M005"),
    "Product", 'Product'[Product],
    "Color", 'Product'[Color]
)
```

## lookup

Request:
```json
{
 "request": "Look up SKU SE-M798 and give me its color.",
 "tables": [
  "Product"
 ],
 "columns": [
  "Product[SKU]",
  "Product[Product]",
  "Product[Color]"
 ],
 "measures": [],
 "filters": [
  "SKU = SE-M798"
 ],
 "output_columns": [
  "Product",
  "Color"
 ],
 "sort": null
}
```

Query:
```dax
EVALUATE
SELECTCOLUMNS(
    FILTER('Product', 'Product'[SKU] = "SE-M798"),
    "Product", 'Product'[Product],
    "Color", 'Product'[Color]
)
```

## by dim

Request:
```json
{
 "request": "Show sales by product color.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Color]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Color",
  "Total Sales"
 ],
 "sort": "by product color"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Color],
    "Total Sales", [Total Sales]
)
ORDER BY 'Product'[Color]
```

## by dim

Request:
```json
{
 "request": "I want to see product cost split by product color.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Color]",
  "Sales[Total Product Cost]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Color",
  "Total Cost"
 ],
 "sort": "by product color"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Cost] = SUM(Sales[Total Product Cost])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Color],
    "Total Cost", [Total Cost]
)
ORDER BY 'Product'[Color]
```

## top n

Request:
```json
{
 "request": "Rank product color by units sold and keep the top 5.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Color]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Top 5"
 ],
 "output_columns": [
  "Color",
  "Units Sold"
 ],
 "sort": "Units Sold descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
TOPN(
5,
SUMMARIZECOLUMNS(
    'Product'[Color],
    "Units Sold", [Units Sold]
),
[Units Sold], DESC
)
ORDER BY [Units Sold] DESC
```

## top n

Request:
```json
{
 "request": "What are the top 5 product values by units sold?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Top 5"
 ],
 "output_columns": [
  "Product",
  "Units Sold"
 ],
 "sort": "Units Sold descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
TOPN(
5,
SUMMARIZECOLUMNS(
    'Product'[Product],
    "Units Sold", [Units Sold]
),
[Units Sold], DESC
)
ORDER BY [Units Sold] DESC
```

## top per group

Request:
```json
{
 "request": "For each product color, what are the top 1 subcategory values by units sold?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Color]",
  "Product[Subcategory]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Top 1 per Color"
 ],
 "output_columns": [
  "Color",
  "Subcategory",
  "Units Sold"
 ],
 "sort": "Color, then Units Sold descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
GENERATE(
    VALUES('Product'[Color]),
    TOPN(1, FILTER(CALCULATETABLE(ADDCOLUMNS(VALUES('Product'[Subcategory]), "Units Sold", [Units Sold])), NOT ISBLANK([Units Sold])), [Units Sold], DESC)
)
ORDER BY 'Product'[Color], [Units Sold] DESC
```

## top per group

Request:
```json
{
 "request": "For each product color, what are the top 3 subcategory values by units sold?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Color]",
  "Product[Subcategory]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [
  "Top 3 per Color"
 ],
 "output_columns": [
  "Color",
  "Subcategory",
  "Units Sold"
 ],
 "sort": "Color, then Units Sold descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
GENERATE(
    VALUES('Product'[Color]),
    TOPN(3, FILTER(CALCULATETABLE(ADDCOLUMNS(VALUES('Product'[Subcategory]), "Units Sold", [Units Sold])), NOT ISBLANK([Units Sold])), [Units Sold], DESC)
)
ORDER BY 'Product'[Color], [Units Sold] DESC
```

## share

Request:
```json
{
 "request": "Show units sold by product category with each one's percentage of the total.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Order Quantity]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Category",
  "Units Sold",
  "Share of Total"
 ],
 "sort": "Units Sold descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Units Sold] = SUM(Sales[Order Quantity])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Units Sold", [Units Sold],
    "Share of Total", DIVIDE([Units Sold], CALCULATE([Units Sold], REMOVEFILTERS('Product')))
)
ORDER BY [Units Sold] DESC
```

## share

Request:
```json
{
 "request": "Show sales by product category with each one's percentage of the total.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Category",
  "Total Sales",
  "Share of Total"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Total Sales", [Total Sales],
    "Share of Total", DIVIDE([Total Sales], CALCULATE([Total Sales], REMOVEFILTERS('Product')))
)
ORDER BY [Total Sales] DESC
```

## above threshold

Request:
```json
{
 "request": "List each product category whose sales exceeds 2,000,000.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Total Sales > 2000000"
 ],
 "output_columns": [
  "Category",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR Summary =
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Total Sales", [Total Sales]
)
EVALUATE
FILTER(Summary, [Total Sales] > 2000000)
ORDER BY [Total Sales] DESC
```

## above threshold

Request:
```json
{
 "request": "Which product category entries had sales over 10,000,000?",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]"
 ],
 "measures": [],
 "filters": [
  "Total Sales > 10000000"
 ],
 "output_columns": [
  "Category",
  "Total Sales"
 ],
 "sort": "Total Sales descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    VAR Summary =
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Total Sales", [Total Sales]
)
EVALUATE
FILTER(Summary, [Total Sales] > 10000000)
ORDER BY [Total Sales] DESC
```
