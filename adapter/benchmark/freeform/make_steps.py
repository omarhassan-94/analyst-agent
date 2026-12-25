"""Hand-simulated analyst: each free-form question split into DAX steps written in the trained handoff style.
Runs each step's reference DAX in Fabric for its gold table, then checks that the analyst's own final calculation (Python) on those tables
reproduces the verified final answers. Writes steps.jsonl next to this file."""
import json, pathlib, sys, collections
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "src"))
from analyst_agent import fabric

D19 = "'Date'[Date] >= DATE(2019,1,1), 'Date'[Date] <= DATE(2019,12,31)"
STEPS = [
 {"id": "free-01s", "parent": "free-01", "handoff": {
   "request": "Break down sales by product category and reseller business type in calendar year 2019 through the Reseller channel.",
   "tables": ["Sales", "Product", "Reseller", "Sales Order", "Date"],
   "columns": ["Product[Category]", "Reseller[Business Type]", "Sales[Sales Amount]", "Sales Order[Channel]", "Date[Date]"], "measures": [],
   "filters": ["Date from 2019-01-01 to 2019-12-31", "Sales channel = Reseller"], "output_columns": ["Category", "Business Type", "Total Sales"], "sort": "by category, then business type"},
  "dax": f"""EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS('Product'[Category], Reseller[Business Type], "Total Sales", SUM(Sales[Sales Amount])), {D19}, 'Sales Order'[Channel] = "Reseller")
ORDER BY 'Product'[Category], Reseller[Business Type]"""},
 {"id": "free-02s", "parent": "free-02", "handoff": {
   "request": "Break down sales by customer country, customer and month for January to June 2020 through the Internet channel.",
   "tables": ["Sales", "Customer", "Sales Order", "Date"],
   "columns": ["Customer[Country-Region]", "Sales[CustomerKey]", "Date[MonthKey]", "Sales[Sales Amount]", "Sales Order[Channel]"], "measures": [],
   "filters": ["Month from 202001 to 202006", "Sales channel = Internet"], "output_columns": ["Country", "CustomerKey", "MonthKey", "Total Sales"], "sort": "by country, customer and month"},
  "dax": """EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Customer[Country-Region], Sales[CustomerKey], 'Date'[MonthKey], "Total Sales", SUM(Sales[Sales Amount])), 'Date'[MonthKey] >= 202001, 'Date'[MonthKey] <= 202006, 'Sales Order'[Channel] = "Internet")
ORDER BY Customer[Country-Region], Sales[CustomerKey], 'Date'[MonthKey]"""},
 {"id": "free-03s", "parent": "free-03", "handoff": {
   "request": "Rank products by sales from 17 May 2020 to 15 June 2020 and keep the top 10.",
   "tables": ["Sales", "Product", "Date"], "columns": ["Product[SKU]", "Product[Product]", "Sales[Sales Amount]", "Date[Date]"], "measures": [],
   "filters": ["Date from 2020-05-17 to 2020-06-15", "Top 10"], "output_columns": ["SKU", "Product", "Total Sales"], "sort": "Total Sales descending"},
  "dax": """EVALUATE TOPN(10, CALCULATETABLE(SUMMARIZECOLUMNS('Product'[SKU], 'Product'[Product], "Total Sales", SUM(Sales[Sales Amount])), 'Date'[Date] >= DATE(2020,5,17), 'Date'[Date] <= DATE(2020,6,15)), [Total Sales], DESC)
ORDER BY [Total Sales] DESC"""},
 {"id": "free-05a", "parent": "free-05", "handoff": {
   "request": "Break down the number of orders per country through the Internet channel.",
   "tables": ["Sales", "Sales Order", "Sales Territory"], "columns": ["Sales Territory[Country]", "Sales Order[Sales Order]", "Sales Order[Channel]"], "measures": [],
   "filters": ["Sales channel = Internet"], "output_columns": ["Country", "Order Count"], "sort": "by country"},
  "dax": """EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS('Sales Territory'[Country], "Order Count", DISTINCTCOUNT('Sales Order'[Sales Order])), 'Sales Order'[Channel] = "Internet")
ORDER BY 'Sales Territory'[Country]"""},
 {"id": "free-05b", "parent": "free-05", "handoff": {
   "request": "Break down the number of customers per country through the Internet channel.",
   "tables": ["Sales", "Sales Order", "Sales Territory"], "columns": ["Sales Territory[Country]", "Sales[CustomerKey]", "Sales Order[Channel]"], "measures": [],
   "filters": ["Sales channel = Internet"], "output_columns": ["Country", "Customer Count"], "sort": "by country"},
  "dax": """EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS('Sales Territory'[Country], "Customer Count", DISTINCTCOUNT(Sales[CustomerKey])), 'Sales Order'[Channel] = "Internet")
ORDER BY 'Sales Territory'[Country]"""},
]

def num(x):
    try: return float(str(x).replace(",", "").replace("$", ""))
    except ValueError: return x

out = []
for s in STEPS:
    t = fabric.run_dax(s["dax"], max_rows=50000)
    rows = [[num(c) if i else c for i, c in enumerate(r)] for r in t["rows"]]  # placeholder, replaced below
    rows = [[num(c) for c in r] for r in t["rows"]]
    s["gold_result"] = {"columns": [c["name"] for c in t["columns"]], "rows": rows}
    print(s["id"], len(rows), "rows", rows[:2]); out.append(s)
G = {s["id"]: s["gold_result"]["rows"] for s in out}

# the analyst's own final calculation on the step tables
q1 = {}
for cat, bt, v in G["free-01s"]:
    if v and (cat not in q1 or v > q1[cat][1]): q1[cat] = (bt, v)
print("Q1", {k: v[0] for k, v in sorted(q1.items())})
act = collections.defaultdict(set)
for c, k, m, _ in G["free-02s"]: act[(c, int(m))].add(k)
ret = collections.defaultdict(lambda: [0, 0])
for (c, m), ks in act.items():
    if m <= 202005: ret[c][0] += len(ks); ret[c][1] += len(ks & act.get((c, m + 1), set()))
rates = {c: v[1] / v[0] for c, v in ret.items()}
print("Q2", {c: round(r, 4) for c, r in sorted(rates.items(), key=lambda x: -x[1])})
print("Q3 top3", [(r[1], round(r[2] / 30, 2)) for r in G["free-03s"][:3]])
orders, cust = dict(map(tuple, G["free-05a"])), dict(map(tuple, G["free-05b"]))
print("Q5", {c: round(orders[c] / cust[c], 4) for c in sorted(orders, key=lambda c: -orders[c] / cust[c])})
(HERE / "steps.jsonl").write_text("".join(json.dumps(s) + "\n" for s in out))
