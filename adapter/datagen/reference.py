"""Independent answers: recompute results in Python from the AdventureWorks sample workbook (no DAX involved)."""
import collections, datetime as D, functools, pathlib, zipfile
import xml.etree.ElementTree as ET

BOOK = pathlib.Path(__file__).resolve().parents[2] / "data" / "source" / "AdventureWorks Sales.xlsx"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def key_date(k):
    """yyyymmdd text to a date; None when the cell is empty."""
    return D.date(int(k[:4]), int(k[4:6]), int(k[6:])) if k else None


def load():
    z = zipfile.ZipFile(BOOK)
    strings = ["".join(t.text or "" for t in si.iter(NS + "t"))
               for si in ET.parse(z.open("xl/sharedStrings.xml")).getroot()]
    names = [s.get("name") for s in ET.parse(z.open("xl/workbook.xml")).getroot().iter(NS + "sheet")]

    def table(name):
        head, out = None, []
        for _, el in ET.iterparse(z.open(f"xl/worksheets/sheet{names.index(name + '_data') + 1}.xml")):
            if el.tag != NS + "row":
                continue
            row = {}
            for c in el.findall(NS + "c"):
                v = c.find(NS + "v")
                if v is not None:
                    row[c.get("r").rstrip("0123456789")] = strings[int(v.text)] if c.get("t") == "s" else v.text
            el.clear()
            if head is None:
                head = row
            else:
                out.append({head[k]: row.get(k) for k in head})
        return out

    product = {r["ProductKey"]: r for r in table("Product")}
    territory = {r["SalesTerritoryKey"]: r for r in table("Sales Territory")}
    reseller = {r["ResellerKey"]: r for r in table("Reseller")}
    customer = {r["CustomerKey"]: r for r in table("Customer")}
    order = {r["SalesOrderLineKey"]: r for r in table("Sales Order")}
    rows = []
    for r in table("Sales"):
        k = r["OrderDateKey"]
        d = D.date(int(k[:4]), int(k[4:6]), int(k[6:]))
        p, t, o = product[r["ProductKey"]], territory[r["SalesTerritoryKey"]], order[r["SalesOrderLineKey"]]
        ship, due = (key_date(r[c]) for c in ("ShipDateKey", "DueDateKey"))
        fy = d.year + (d.month >= 7)
        rows.append({
            "date": d, "ship": ship, "due": due, "month": d.year * 100 + d.month, "fy": f"FY{fy}",
            "quarter": f"FY{fy} Q{(d.month - 7) % 12 // 3 + 1}",
            "list_price": float(p["List Price"]), "sales": float(r["Sales Amount"]), "cost": float(r["Total Product Cost"]), "qty": int(r["Order Quantity"]), "disc": float(r["Unit Price Discount Pct"]), "ext": float(r["Extended Amount"]),
            "category": p["Category"], "subcategory": p["Subcategory"], "product": p["Product"], "color": p["Color"],
            "country": t["Country"], "region": t["Region"], "group": t["Group"],
            "business_type": reseller[r["ResellerKey"]]["Business Type"], "reseller": reseller[r["ResellerKey"]]["Reseller"],
            "channel": o["Channel"], "order": o["Sales Order"],
            "customer": int(r["CustomerKey"]), "customer_country": customer[r["CustomerKey"]]["Country-Region"],
        })
    return rows, list(product.values())


ROWS, PRODUCTS = load()


_VALUES = {}


def value(measure, rows):
    key = (measure, id(rows))
    if key not in _VALUES:
        _VALUES[key] = (rows, _value(measure, rows))
    return _VALUES[key][1]


def _value(measure, rows):
    if not rows:
        return None
    if measure in ("sales", "cost", "qty"):
        return sum(r[measure] for r in rows)
    if measure == "lines":
        return len(rows)
    if measure == "margin":
        return sum(r["sales"] - r["cost"] for r in rows)
    if measure == "margin_pct":
        return value("margin", rows) / value("sales", rows)
    if measure == "orders":
        return len({r["order"] for r in rows})
    if measure == "customers":
        return len({r["customer"] for r in rows if r["customer"] != -1}) or None
    if measure == "aov":
        return value("sales", rows) / value("orders", rows)
    raise KeyError(measure)


_CACHE = {}


def cached(fn):
    def wrap(rows, *args):
        key = (fn.__name__, id(rows), repr(args))
        if key not in _CACHE:
            _CACHE[key] = (rows, fn(rows, *args))  # keeping rows alive keeps its id unique
        return _CACHE[key][1]
    return wrap


@cached
def group(rows, *keys):
    out = collections.defaultdict(list)
    for r in rows:
        out[tuple(r[k] for k in keys)].append(r)
    return out


@cached
def where(rows, filters):
    for k, v in filters:
        rows = group(rows, k).get((v,), [])
    return rows


@cached
def between(rows, start, end):
    return [r for r in rows if start <= r["date"] <= end]


LAST_FULL_MONTH = 202005  # data ends on 2020-06-15, so June 2020 is incomplete
DATA_END = D.date(2020, 6, 15)


def shift(month, n):
    """yyyymm plus n months."""
    index = month // 100 * 12 + month % 100 - 1 + n
    return index // 12 * 100 + index % 12 + 1


@functools.lru_cache(None)
def customer_orders():
    """customer -> order lines sorted by date; customer -1 (not applicable) is left out."""
    out = collections.defaultdict(list)
    for r in ROWS:
        if r["customer"] != -1:
            out[r["customer"]].append(r)
    for lines in out.values():
        lines.sort(key=lambda r: r["date"])
    return dict(out)


def first_month(lines):
    return lines[0]["month"]
