"""Load the pulled Contoso tables into one flat pandas frame (one row per sales row) for computing expected answers."""
import glob, pathlib
import pandas as pd

RAW = pathlib.Path(__file__).resolve().parents[2] / "data" / "contoso" / "raw"


def money(s):
    s = s.astype(str).str.strip()
    neg = s.str.startswith("(") | s.str.startswith("-")
    v = pd.to_numeric(s.str.replace(r"[\$,()\-]", "", regex=True))
    return v.where(~neg, -v)


def table(name):
    df = pd.read_csv(RAW / f"{name}.csv", dtype=str, keep_default_na=False)
    df.columns = [c.split(" ", 1)[1] if c.startswith(name + " ") else c for c in df.columns]
    return df


def load():
    sales = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(str(RAW / "Sales_*.csv")))])
    sales.columns = [c.replace("Sales ", "") for c in sales.columns]
    for c in ["UnitCost", "UnitPrice", "ReturnAmount", "DiscountAmount", "TotalCost", "SalesAmount"]:
        sales[c] = money(sales[c])
    for c in ["SalesQuantity", "ReturnQuantity", "DiscountQuantity", "channelKey", "StoreKey", "ProductKey", "PromotionKey"]:
        sales[c] = pd.to_numeric(sales[c])
    sales["Date"] = pd.to_datetime(sales["DateKey"], format="%m/%d/%Y %H:%M:%S")
    sales["Year"], sales["Month"] = sales["Date"].dt.year, sales["Date"].dt.month
    sales["Quarter"] = sales["Date"].dt.quarter
    sales["Margin"] = sales["SalesAmount"] - sales["TotalCost"]
    prod = table("Product")[["ProductName", "BrandName", "ClassName", "ProductKey", "ProductSubcategoryKey", "UnitPrice", "UnitCost"]].rename(columns={"UnitPrice": "ListPrice", "UnitCost": "ListCost"})
    prod["ProductKey"] = pd.to_numeric(prod["ProductKey"])
    sub = table("ProductSubcategory"); cat = table("ProductCategory")
    prod = prod.merge(sub, on="ProductSubcategoryKey", how="left").merge(cat, on="ProductCategoryKey", how="left")
    stores = table("Stores")[["StoreKey", "GeographyKey", "StoreType", "StoreName", "EmployeeCount", "SellingAreaSize"]]
    stores["StoreKey"] = pd.to_numeric(stores["StoreKey"])
    geo = table("Geography")[["GeographyKey", "ContinentName", "RegionCountryName"]]
    stores = stores.merge(geo, on="GeographyKey", how="left")
    ch = table("Channel").rename(columns={"Channel": "channelKey"}); ch["channelKey"] = pd.to_numeric(ch["channelKey"])
    pr = table("Promotion")[["PromotionKey", "PromotionName"]]; pr["PromotionKey"] = pd.to_numeric(pr["PromotionKey"])
    df = (sales.merge(prod, on="ProductKey", how="left").merge(stores, on="StoreKey", how="left")
          .merge(ch, on="channelKey", how="left").merge(pr, on="PromotionKey", how="left"))
    return df, prod, stores
