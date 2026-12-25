"""Alternative names for the AdventureWorks tables, columns and measures. Only names change, never the logic."""

TABLES = ["Sales", "Sales Order", "Sales Territory", "Reseller", "Date", "Product", "Customer"]
COLUMNS = {  # original table -> columns
    "Sales": ["Sales Amount", "Total Product Cost", "Order Quantity", "CustomerKey", "OrderDateKey", "ShipDateKey", "DueDateKey"],
    "Sales Order": ["Sales Order", "Channel"],
    "Sales Territory": ["Country", "Region", "Group"],
    "Reseller": ["Business Type", "Reseller"],
    "Customer": ["Country-Region"],
    "Date": ["Date", "MonthKey", "Month", "Fiscal Year", "Fiscal Quarter"],
    "Product": ["SKU", "Product", "Category", "Subcategory", "Color", "List Price", "Standard Cost", "Model"],
}
COLUMN_ORDER = ["Sales", "Sales Order", "Sales Territory", "Reseller", "Customer", "Date", "Product"]  # the order the name lists below follow
MEASURES = ["Total Sales", "Total Cost", "Units Sold", "Order Lines", "Total Margin", "Margin %", "Order Count", "Customer Count",
            "Average Order Value"]


def build(tables, columns, measures):
    names = dict(zip(TABLES, tables))
    flat = [(t, c) for t in COLUMN_ORDER for c in COLUMNS[t]]
    assert len(flat) == len(columns), (len(flat), len(columns))
    names.update({f"{t}.{c}": new for (t, c), new in zip(flat, columns)})
    names.update({f"measure.{m}": new for m, new in zip(MEASURES, measures)})
    return names


SCHEMAS = {
    "A": build(
        ["Orders", "Order Header", "Territory", "Partner", "Time Periods", "Item", "Client"],
        ["Revenue", "Cost of Goods", "Units", "ClientID", "OrderDayID", "DispatchDayID", "PromiseDayID",
         "Order Number", "Sales Route",
         "Nation", "Area", "Zone",
         "Partner Type", "Partner Name",
         "Client Nation",
         "Day", "YearMonth", "Month Label", "FY", "FY Quarter",
         "Item Code", "Item Name", "Department", "Line", "Shade", "Catalog Price", "Unit Cost", "Model Family"],
        ["Revenue Total", "Cost Total", "Units Total", "Line Count", "Profit", "Profit Rate", "Orders Placed", "Active Clients", "Basket Value"]),
    "B": build(
        ["fact_orders", "dim_order", "dim_territory", "dim_reseller", "dim_date", "dim_product", "dim_customer"],
        ["sales_amount", "product_cost", "order_qty", "customer_id", "order_date_id", "ship_date_id", "due_date_id",
         "order_no", "channel_name",
         "country_name", "region_name", "territory_group",
         "reseller_type", "reseller_name",
         "customer_country",
         "calendar_date", "month_id", "month_label", "fiscal_year", "fiscal_quarter",
         "sku_code", "product_name", "category_name", "subcategory_name", "color_name", "list_price", "std_cost", "model_name"],
        ["m_sales", "m_cost", "m_units", "m_lines", "m_margin", "m_margin_pct", "m_orders", "m_customers", "m_aov"]),
    "C": build(
        ["FactSales", "DimOrder", "DimGeography", "DimVendor", "DimDate", "DimProduct", "DimBuyer"],
        ["NetAmount", "CostAmount", "Qty", "BuyerKey", "DateKey", "ShipKey", "DueKey",
         "OrderCode", "ChannelName",
         "CountryName", "RegionName", "GeoGroup",
         "VendorType", "VendorName",
         "BuyerCountry",
         "FullDate", "YearMonthKey", "MonthName", "FiscalYearName", "FiscalQtr",
         "ProductCode", "ProductName", "CategoryName", "SubCategoryName", "ColourName", "ListPrice", "StandardCost", "ModelName"],
        ["Net Sales", "Total Cost Amount", "Quantity", "Line Items", "Gross Profit", "Gross Profit %", "Distinct Orders", "Distinct Buyers", "Avg Basket"]),
    # Used only by the benchmark, never in training.
    "D": build(
        ["Transactions", "TxnHeader", "Regions", "Vendors", "Dates", "Catalog", "Contacts"],
        ["Amount", "CostValue", "Quantity", "ContactId", "DateId", "SentId", "DeadlineId",
         "TxnNumber", "Medium",
         "Nation", "District", "Cluster",
         "VendorCategory", "VendorLabel",
         "ContactNation",
         "CalDate", "PeriodKey", "PeriodName", "FiscalYr", "FiscalQ",
         "Code", "ProductLabel", "Family", "Segment", "Hue", "MSRP", "BaseCost", "Series"],
        ["Gross Revenue", "Spend", "Volume", "Row Count", "Contribution", "Contribution Ratio", "Transactions Count", "Contact Count", "Avg Transaction"]),
}
for _k, _names in SCHEMAS.items():
    assert len(set(_names.values())) == len(_names), _k  # no two things share a name
    others = [v for k, v in _names.items() if not k.startswith("measure.")]
    for _m in (v for k, v in _names.items() if k.startswith("measure.")):
        assert not any(_m in o for o in others), (_k, _m)  # a measure name must not hide inside another name

# Meaning check: what each original column must have been renamed to, so a mix-up in the lists is caught.
EXPECTED = {
    "A": {"Sales.Sales Amount": "Revenue", "Customer.Country-Region": "Client Nation", "Date.Date": "Day", "Date.Fiscal Year": "FY",
          "Product.Category": "Department", "Product.Model": "Model Family", "Sales Territory.Country": "Nation", "Reseller.Reseller": "Partner Name"},
    "B": {"Sales.Sales Amount": "sales_amount", "Customer.Country-Region": "customer_country", "Date.Date": "calendar_date",
          "Date.Fiscal Quarter": "fiscal_quarter", "Product.Category": "category_name", "Product.Model": "model_name",
          "Sales Order.Channel": "channel_name", "Sales Territory.Region": "region_name"},
    "C": {"Sales.Sales Amount": "NetAmount", "Customer.Country-Region": "BuyerCountry", "Date.Date": "FullDate",
          "Date.MonthKey": "YearMonthKey", "Product.Category": "CategoryName", "Product.Model": "ModelName",
          "Sales Territory.Group": "GeoGroup", "Reseller.Business Type": "VendorType"},
    "D": {"Sales.Sales Amount": "Amount", "Customer.Country-Region": "ContactNation", "Date.Date": "CalDate",
          "Date.Fiscal Year": "FiscalYr", "Product.Category": "Family", "Product.Model": "Series",
          "Sales Order.Sales Order": "TxnNumber", "Sales Territory.Region": "District"},
}
for _k, _pairs in EXPECTED.items():
    for _key, _want in _pairs.items():
        assert SCHEMAS[_k][_key] == _want, (_k, _key, SCHEMAS[_k][_key], _want)
