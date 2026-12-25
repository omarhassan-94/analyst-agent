# Margin by product, category or period

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## margin table

Request:
```json
{
 "request": "How profitable is each product category? Include sales, margin and margin %.",
 "tables": [
  "Product",
  "Sales"
 ],
 "columns": [
  "Product[Category]",
  "Sales[Sales Amount]",
  "Sales[Total Product Cost]"
 ],
 "measures": [],
 "filters": [],
 "output_columns": [
  "Category",
  "Total Sales",
  "Total Margin",
  "Margin %"
 ],
 "sort": "Margin % descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    MEASURE Sales[Total Margin] = SUM(Sales[Sales Amount]) - SUM(Sales[Total Product Cost])
    MEASURE Sales[Margin %] = DIVIDE(SUM(Sales[Sales Amount]) - SUM(Sales[Total Product Cost]), SUM(Sales[Sales Amount]))
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Category],
    "Total Sales", [Total Sales],
    "Total Margin", [Total Margin],
    "Margin %", [Margin %]
)
ORDER BY [Margin %] DESC
```

## margin table

Request:
```json
{
 "request": "How profitable is each product color in FY2019? Include sales, margin and margin %.",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Color]",
  "Sales[Sales Amount]",
  "Sales[Total Product Cost]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Fiscal year = FY2019"
 ],
 "output_columns": [
  "Color",
  "Total Sales",
  "Total Margin",
  "Margin %"
 ],
 "sort": "Margin % descending"
}
```

Query:
```dax
DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
    MEASURE Sales[Total Margin] = SUM(Sales[Sales Amount]) - SUM(Sales[Total Product Cost])
    MEASURE Sales[Margin %] = DIVIDE(SUM(Sales[Sales Amount]) - SUM(Sales[Total Product Cost]), SUM(Sales[Sales Amount]))
EVALUATE
SUMMARIZECOLUMNS(
    'Product'[Color],
    TREATAS({ "FY2019" }, 'Date'[Fiscal Year]),
    "Total Sales", [Total Sales],
    "Total Margin", [Total Margin],
    "Margin %", [Margin %]
)
ORDER BY [Margin %] DESC
```
