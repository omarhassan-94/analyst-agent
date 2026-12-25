---
description: Contoso business definitions (sales, net sales, margin, discount rate, return rate, store measures) and defaults for ambiguous terms.
---
# Contoso glossary

| Term | Definition used (state it in the plan) | Built from |
|---|---|---|
| Sales, revenue | Sum of SalesAmount. This is **after discounts and before returns**: SalesAmount = SalesQuantity x UnitPrice - DiscountAmount (exact in the data). | Sales[SalesAmount] |
| Net sales | SalesAmount minus ReturnAmount. Use only when the user asks for net of returns. | |
| Gross sales (list value) | Sum of SalesQuantity x UnitPrice, i.e. SalesAmount + DiscountAmount. Needs a per-row calculation: ask the writer for SalesAmount and DiscountAmount separately and add in Python. | |
| Cost | Sum of TotalCost. | Sales[TotalCost] |
| Gross margin | SalesAmount minus TotalCost. | |
| Margin % | Gross margin divided by SalesAmount (ratio of sums). All data: 57.4%. | |
| Units | Sum of SalesQuantity. | Sales[SalesQuantity] |
| Discount amount | Sum of DiscountAmount. Discount rate = DiscountAmount / (SalesAmount + DiscountAmount), the share of list value given away. Sales with PromotionKey 1 ('No Discount') have none. | |
| Returns | ReturnAmount and ReturnQuantity are recorded on the sale row. Return rate = ReturnAmount / SalesAmount (by value) or ReturnQuantity / SalesQuantity (by units). Say which. | |
| Channel | Catalog, Online, Reseller or Store. | Channel[ChannelName] |
| Store | A selling point: 299 physical stores plus 3 online, 3 reseller and 1 catalog pseudo-store. "Number of stores" usually means physical stores: StoreType = Store. | Stores |
| Open / closed store | Stores[Status]: On = open, Off = closed (CloseReason says why). | |
| Sales per store | Sales divided by the distinct stores that had sales in the window. State the store set. | |
| Brand / manufacturer | Product[BrandName] and Product[Manufacturer] (ten of each; mostly one-to-one). | Product |
| Class | Product[ClassName]: Economy, Regular, Deluxe. | |
| Category / subcategory | ProductCategory[ProductCategory] and ProductSubcategory[ProductSubcategory]; products reach them through the snowflake. | |
| Promotion | Promotion[PromotionName] (10 names across 28 promotion keys, with seasonal and regional variants), DiscountPercent 0 to 0.2. | |
| Year, quarter, month | Calendar year (Calendar[Year]), QuarterOfYear 1 to 4 (combine with Year), MonthOfYear 1 to 12 / MonthName. | Calendar |
| Region | Ambiguous: continent (ContinentName), country (RegionCountryName) or a state. Default: country; say so. | Geography via Stores |

## Defaults when the user does not say
Measure: SalesAmount. Channel: all four. Period: all three years. Year: calendar. Region: country. Products: category level. Top N: 10. Percent change: later period vs earlier period.
