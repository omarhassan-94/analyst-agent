# Contoso Sales: schema reference

Generated from the live semantic model (tables, columns, relationships) and a data profile. Use these exact names in handoffs. Names with spaces or special characters are written with single quotes in DAX; the writer handles that.

## Tables

| Table | Rows | Role |
|---|---|---|
| Calendar | 5,113 | Daily calendar 2005-01-01 to 2018-12-31 (5,113 days) with calendar Year, QuarterOfYear, MonthOfYear, MonthName |
| Channel | 4 | Four sales channels: Catalog, Online, Reseller, Store |
| Geography | 674 | 674 rows that mix levels (GeographyType = City, State/Province, Country/Region, Continent) |
| Product | 1,690 | 1,690 products (one row per colour/variant), each with Manufacturer, BrandName, ClassName (Economy/Regular/Deluxe), UnitCost, UnitPrice |
| ProductCategory | 8 | 8 categories, 6 of which have sales: Computers, Cameras and camcorders, TV and Video, Cell phones, Music Movies and Audio Books, Audio |
| ProductSubcategory | 44 | 44 subcategories; each points to a ProductCategory |
| Promotion | 28 | 28 promotions (PromotionKey 1 'No Discount' is the default) |
| Sales | 2,282,482 | Fact table, 2,282,482 rows, 2011-01-01 to 2013-12-31 |
| Stores | 306 | 306 selling points: 299 physical stores plus pseudo-stores for the Online (3), Reseller (3) and Catalog (1) channels |

## Relationships (many side -> one side)

- 'Sales'[PromotionKey] -> 'Promotion'[PromotionKey]  (filters both ways: 'Promotion' and 'Sales' filter each other)
- 'Sales'[channelKey] -> 'Channel'[Channel]  (filters both ways: 'Channel' and 'Sales' filter each other)
- 'Sales'[ProductKey] -> 'Product'[ProductKey]  (filters both ways: 'Product' and 'Sales' filter each other)
- 'Sales'[StoreKey] -> 'Stores'[StoreKey]  (filters both ways: 'Stores' and 'Sales' filter each other)
- 'Sales'[DateKey] -> 'Calendar'[DateKey]  (one-way filter: 'Calendar' filters 'Sales')
- 'Stores'[GeographyKey] -> 'Geography'[GeographyKey]  (filters both ways: 'Geography' and 'Stores' filter each other)
- 'ProductSubcategory'[ProductCategoryKey] -> 'ProductCategory'[ProductCategoryKey]  (filters both ways: 'ProductCategory' and 'ProductSubcategory' filter each other)
- 'Product'[ProductSubcategoryKey] -> 'ProductSubcategory'[ProductSubcategoryKey]  (filters both ways: 'ProductSubcategory' and 'Product' filter each other)

## Saved measures

None. Every total (sales, cost, margin, counts) is calculated inside the query by the writer. Leave `measures` empty in handoffs.

## Calendar

Daily calendar 2005-01-01 to 2018-12-31 (5,113 days) with calendar Year, QuarterOfYear, MonthOfYear, MonthName. Sales exist only for 2011-2013. Calendar year, not fiscal year.

- `Calendar[DateKey]`: DateTime; 5,113 distinct; range 1/1/2005 12:00:00 AM to 12/31/2018 12:00:00 AM
- `Calendar[MonthName]`: Text; 12 distinct; values: April, August, December, February, January, July, June, March, May, November, October, September
- `Calendar[DayOfWeekName]`: Text; 7 distinct; values: Friday, Monday, Saturday, Sunday, Thursday, Tuesday, Wednesday
- `Calendar[Year]`: Integer; 14 distinct; range 2005 to 2018
- `Calendar[QuarterOfYear]`: Integer; 4 distinct; range 1 to 4
- `Calendar[MonthOfYear]`: Integer; 12 distinct; range 1 to 12
- `Calendar[DayOfMonth]`: Integer; 31 distinct; range 1 to 31

## Channel

Four sales channels: Catalog, Online, Reseller, Store. Related to Sales through channelKey (note lower-case c).

- `Channel[Channel]`: Integer; 4 distinct; range 1 to 4
- `Channel[ChannelName]`: Text; 4 distinct; values: Catalog, Online, Reseller, Store

## Geography

674 rows that mix levels (GeographyType = City, State/Province, Country/Region, Continent). RegionCountryName is blank on continent rows. Use it through Stores.

- `Geography[GeographyKey]`: Double; 674 distinct; range 1 to 952
- `Geography[GeographyType]`: Text; 4 distinct; values: City, Continent, Country/Region, State/Province
- `Geography[ContinentName]`: Text; 3 distinct; values: Asia, Europe, North America
- `Geography[RegionCountryName]`: Text; 35 distinct; e.g. 'Canada', 'Bhutan', 'Armenia', ''

## Product

1,690 products (one row per colour/variant), each with Manufacturer, BrandName, ClassName (Economy/Regular/Deluxe), UnitCost, UnitPrice. Category comes through ProductSubcategory then ProductCategory (a snowflake).

- `Product[ProductName]`: Text; 1,690 distinct; e.g. 'A. Datum Advanced Digital Camera M300 Orange', 'A. Datum Advanced Digital Camera M300 Grey', 'A. Datum Advanced Digital Camera M300 Azure', 'A. Datum Advanced Digital Camera M300 Green'
- `Product[ProductDescription]`: Text; 516 distinct; e.g. '1.7x Magnification, autofocus feature, high grade construction', '1.60GHz dual processor, 2GB DDR2 memories, 30GB 5400RPM hard drive', '1.6GHz CPU, 1GB DDR2 SDRAM, 60GB hard drive (2.2 pounds)', '1.60GHz dual processor, 1GB DDR2 memory, 30GB 5400RPM hard drive'
- `Product[Manufacturer]`: Text; 10 distinct; values: A. Datum Corporation, Adventure Works, Contoso, Ltd, Fabrikam, Inc., Litware, Inc., Northwind Traders, Proseware, Inc., Southridge Video, The Phone Company, Wide World Importers
- `Product[BrandName]`: Text; 10 distinct; values: A. Datum, Adventure Works, Contoso, Fabrikam, Litware, Northwind Traders, Proseware, Southridge Video, The Phone Company, Wide World Importers
- `Product[ClassName]`: Text; 3 distinct; values: Deluxe, Economy, Regular
- `Product[UnitCost]`: Decimal; 397 distinct; range $0.48 to $960.82
- `Product[UnitPrice]`: Decimal; 350 distinct; range $0.95 to $2,899.99
- `Product[ProductKey]`: Integer; 1,690 distinct; range 1 to 2517
- `Product[ProductSubcategoryKey]`: Integer; 22 distinct; range 1 to 35

## ProductCategory

8 categories, 6 of which have sales: Computers, Cameras and camcorders, TV and Video, Cell phones, Music Movies and Audio Books, Audio. (Games and Toys and Home Appliances have no sales.)

- `ProductCategory[ProductCategoryKey]`: Integer; 8 distinct; range 1 to 8
- `ProductCategory[ProductCategory]`: Text; 8 distinct; values: Audio, Cameras and camcorders, Cell phones, Computers, Games and Toys, Home Appliances, Music, Movies and Audio Books, TV and Video

## ProductSubcategory

44 subcategories; each points to a ProductCategory.

- `ProductSubcategory[ProductSubcategoryKey]`: Integer; 44 distinct; range 1 to 48
- `ProductSubcategory[ProductSubcategory]`: Text; 44 distinct; e.g. 'Boxed Games', 'Bluetooth Headphones', 'Air Conditioners', 'Audio Accessories'
- `ProductSubcategory[ProductCategoryKey]`: Integer; 8 distinct; range 1 to 8

## Promotion

28 promotions (PromotionKey 1 'No Discount' is the default). Name, DiscountPercent (0 to 0.2) and start/end dates. Sales carry the promotion key.

- `Promotion[PromotionKey]`: Integer; 28 distinct; range 1 to 28
- `Promotion[PromotionLabel]`: Text; 28 distinct; values: 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016, 017, 018, 019, 020, 021, 022, 023, 024, 025, 026, 027, 028
- `Promotion[PromotionName]`: Text; 10 distinct; values: Asian Holiday Promotion, Asian Spring Promotion, Asian Summer Promotion, European Back-to-Scholl Promotion, European Holiday Promotion, European Spring Promotion, No Discount, North America Back-to-School Promotion, North America Holiday Promotion, North America Spring Promotion
- `Promotion[DiscountPercent]`: Double; 6 distinct; range 0 to 0.2
- `Promotion[StartDate]`: DateTime; 22 distinct; range 1/1/2007 12:00:00 AM to 11/1/2013 12:00:00 AM
- `Promotion[EndDate]`: DateTime; 19 distinct; range 3/31/2011 12:00:00 AM to 12/31/2014 12:00:00 AM

## Sales

Fact table, 2,282,482 rows, 2011-01-01 to 2013-12-31. One row per date/channel/store/product/promotion (an aggregated sales line): there is NO customer key and NO order number, so customers, orders, repeat purchase and retention cannot be analysed. SalesAmount = SalesQuantity x UnitPrice - DiscountAmount (exact). Returns are separate columns (ReturnQuantity, ReturnAmount); SalesAmount is not net of returns.

- `Sales[DateKey]`: DateTime; 1,096 distinct; range 1/1/2011 12:00:00 AM to 12/31/2013 12:00:00 AM
- `Sales[channelKey]`: Integer; 4 distinct; range 1 to 4
- `Sales[StoreKey]`: Integer; 306 distinct; range 1 to 310
- `Sales[ProductKey]`: Integer; 1,689 distinct; range 1 to 2517
- `Sales[PromotionKey]`: Integer; 28 distinct; range 1 to 28
- `Sales[UnitCost]`: Decimal; 397 distinct; range $0.48 to $960.82
- `Sales[UnitPrice]`: Decimal; 350 distinct; range $0.95 to $2,899.99
- `Sales[SalesQuantity]`: Integer; 98 distinct; range 4 to 2880
- `Sales[ReturnQuantity]`: Integer; 6 distinct; range 0 to 5
- `Sales[ReturnAmount]`: Decimal; 782 distinct; range $0 to $9,996
- `Sales[DiscountQuantity]`: Integer; 23 distinct; range 0 to 24
- `Sales[DiscountAmount]`: Decimal; 8,572 distinct; range $0 to $6,497.4
- `Sales[TotalCost]`: Decimal; 14,114 distinct; range $1.92 to $84,115.2
- `Sales[SalesAmount]`: Decimal; 51,717 distinct; range $3.04 to $235,467

## Stores

306 selling points: 299 physical stores plus pseudo-stores for the Online (3), Reseller (3) and Catalog (1) channels. StoreType repeats the channel names. Status On/Off (closed stores are Off, with CloseReason). Related to Geography.

- `Stores[StoreKey]`: Double; 306 distinct; range 1 to 310
- `Stores[GeographyKey]`: Double; 263 distinct; range 424 to 952
- `Stores[StoreType]`: Text; 4 distinct; values: Catalog, Online, Reseller, Store
- `Stores[StoreName]`: Text; 306 distinct; e.g. 'Contoso Annapolis Store', 'Contoso Anchorage Store', 'Contoso Amsterdam Store', 'Contoso Alexandria Store'
- `Stores[Status]`: Text; 2 distinct; values: Off, On
- `Stores[CloseReason]`: Text; 3 distinct; values: Relocation, Store
- `Stores[EmployeeCount]`: Double; 47 distinct; range 7 to 325
- `Stores[SellingAreaSize]`: Double; 15 distinct; range 450 to 93800
