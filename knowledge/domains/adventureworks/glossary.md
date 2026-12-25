---
description: AdventureWorks business definitions (sales, margin, customers, retention, run rate...) and the default reading of ambiguous terms.
---
# AdventureWorks glossary

| Term | Definition used (state it in the plan) | Built from |
|---|---|---|
| Sales, revenue | Sum of Sales Amount. Not net of anything (there are no returns or discounts in the data). | Sales[Sales Amount] |
| Cost | Sum of Total Product Cost (cost of goods sold). | Sales[Total Product Cost] |
| Gross margin | Sales Amount minus Total Product Cost. | both |
| Margin % | Gross margin divided by sales (a ratio of sums, not an average of line ratios). | both |
| Units | Sum of Order Quantity. | Sales[Order Quantity] |
| Order line | One row of Sales. 121,253 in total. | |
| Order | Distinct Sales Order number. 31,455 in total. | 'Sales Order'[Sales Order] |
| Average order value | Sales divided by distinct orders. | |
| Customer | A distinct CustomerKey other than -1. Internet orders only. Names are not unique. | Sales[CustomerKey] |
| Reseller | A reseller account (ResellerKey other than -1). Reseller orders have no customer. | |
| Channel | Internet (consumer web orders) or Reseller (business accounts). | 'Sales Order'[Channel] |
| Business type | The type of a **reseller**: Specialty Bike Shop, Value Added Reseller or Warehouse. It is not the channel. Reseller orders only. | Reseller[Business Type] |
| Fiscal year | Starts 1 July. FY2019 = 2018-07-01 to 2019-06-30. Use it when the user says "FY" or "fiscal". | Date[Fiscal Year] |
| Calendar year | 1 Jan to 31 Dec. Not a column: use a date range. **A bare four-digit year ("in 2019", "2019 sales") means calendar year.** For "last year" or "this year" without a number, state which you chose. | Date[Date] |
| Region | Ambiguous: country (Country), sales region (Region, e.g. Southwest) or group (Group, e.g. Europe). Default: Country; state it. | Sales Territory |
| Active customer (month) | At least one order in that month. | |
| New customer | Their first-ever order falls in the period. | |
| Repeat customer | Two or more distinct orders in the window. | |
| Retained (month) | Active in the month and in the following month. Retention % = retained / active in the first month. | |
| Lapsed | Ordered in the base period but not in the later period. | |
| Daily run rate | Recent sales per day: sales in a window divided by the number of days in it. Default window when unstated: **the last 30 days of data, 2020-05-17 to 2020-06-15, divided by 30**. Another window (latest full month, last quarter) only if the user asks. Always state the window. | |
| Concentration / share of top N | Sales of the top N members divided by total sales. | |
| Loyal customers | Ambiguous. Offer: repeat rate, monthly retention, or order count. Default if the user does not choose: share of customers with 2+ orders. | |

## Defaults when the user does not say
Measure: sales amount (not units, not margin). Channel: both. Period: all data. Year: calendar when a number is given (2019), fiscal only when FY or fiscal is said. Region: country. Products: group by product name or SKU. Top N: 10.
