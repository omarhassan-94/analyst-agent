# Splitting a revenue change into price, volume and mix effects

Worked examples from verified queries. The table, column and measure names belong to the AdventureWorks model: copy the *structure*, and use only the names given in your request.

## pvm all

Request:
```json
{
 "request": "How much of the sales change between FY2018 and FY2020 came from price, from volume, from mix, and from new or discontinued products? Include the total change.",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2018",
  "Later period = FY2020",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Effect",
  "Amount"
 ],
 "sort": "as listed"
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2018"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2018"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2020"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2020"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
UNION(
    ROW("Effect", "Price Effect", "Amount", SUMX(Both, ([@R1] / [@Q1] - [@R0] / [@Q0]) * [@Q1])),
    ROW("Effect", "Volume Effect", "Amount", (DIVIDE(SumQ1, SumQ0) - 1) * SumR0),
    ROW("Effect", "Mix Effect", "Amount", SUMX(Both, [@R0] / [@Q0] * ([@Q1] - [@Q0] * DIVIDE(SumQ1, SumQ0)))),
    ROW("Effect", "New / Discontinued", "Amount", SUMX(FILTER(PerProduct, NOT ([@Q0] > 0 && [@Q1] > 0)), [@R1] - [@R0])),
    ROW("Effect", "Total Change", "Amount", SUMX(PerProduct, [@R1] - [@R0]))
)
```

## pvm all

Request:
```json
{
 "request": "How much of the sales change between FY2019 and FY2020 came from price, from volume, from mix, and from new or discontinued products? Include the total change.",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2019",
  "Later period = FY2020",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Effect",
  "Amount"
 ],
 "sort": "as listed"
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2019"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2020"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2020"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
UNION(
    ROW("Effect", "Price Effect", "Amount", SUMX(Both, ([@R1] / [@Q1] - [@R0] / [@Q0]) * [@Q1])),
    ROW("Effect", "Volume Effect", "Amount", (DIVIDE(SumQ1, SumQ0) - 1) * SumR0),
    ROW("Effect", "Mix Effect", "Amount", SUMX(Both, [@R0] / [@Q0] * ([@Q1] - [@Q0] * DIVIDE(SumQ1, SumQ0)))),
    ROW("Effect", "New / Discontinued", "Amount", SUMX(FILTER(PerProduct, NOT ([@Q0] > 0 && [@Q1] > 0)), [@R1] - [@R0])),
    ROW("Effect", "Total Change", "Amount", SUMX(PerProduct, [@R1] - [@R0]))
)
```

## pvm price

Request:
```json
{
 "request": "How much of the change in sales between FY2019 and FY2020 came from price?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2019",
  "Later period = FY2020",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Price Effect"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2019"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2020"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2020"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
ROW("Price Effect", SUMX(Both, ([@R1] / [@Q1] - [@R0] / [@Q0]) * [@Q1]))
```

## pvm price

Request:
```json
{
 "request": "How much of the change in sales between FY2018 and FY2019 came from price?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2018",
  "Later period = FY2019",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Price Effect"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2018"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2018"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2019"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
ROW("Price Effect", SUMX(Both, ([@R1] / [@Q1] - [@R0] / [@Q0]) * [@Q1]))
```

## pvm volume

Request:
```json
{
 "request": "What is the volume effect on sales between FY2019 and FY2020?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2019",
  "Later period = FY2020",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Volume Effect"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2019"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2020"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2020"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
ROW("Volume Effect", (DIVIDE(SumQ1, SumQ0) - 1) * SumR0)
```

## pvm volume

Request:
```json
{
 "request": "What is the volume effect on sales between FY2018 and FY2019?",
 "tables": [
  "Product",
  "Sales",
  "Date"
 ],
 "columns": [
  "Product[Product]",
  "Sales[Order Quantity]",
  "Sales[Sales Amount]",
  "Date[Fiscal Year]"
 ],
 "measures": [],
 "filters": [
  "Earlier period = FY2018",
  "Later period = FY2019",
  "Compare products by name",
  "Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
  "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
  "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
  "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"
 ],
 "output_columns": [
  "Volume Effect"
 ],
 "sort": null
}
```

Query:
```dax
DEFINE
    VAR PerProduct = ADDCOLUMNS(VALUES('Product'[Product]), "@Q0", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2018"), "@R0", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2018"), "@Q1", CALCULATE(SUM(Sales[Order Quantity]), 'Date'[Fiscal Year] = "FY2019"), "@R1", CALCULATE(SUM(Sales[Sales Amount]), 'Date'[Fiscal Year] = "FY2019"))
    VAR Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)
    VAR SumQ0 = SUMX(Both, [@Q0])
    VAR SumQ1 = SUMX(Both, [@Q1])
    VAR SumR0 = SUMX(Both, [@R0])
EVALUATE
ROW("Volume Effect", (DIVIDE(SumQ1, SumQ0) - 1) * SumR0)
```
