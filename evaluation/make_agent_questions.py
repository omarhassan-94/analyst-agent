"""Builds evaluation/agent_questions.jsonl: end-to-end questions for the analyst agent in both domains, with gold results computed by
direct DAX (written by hand, not by the writer model) and a note on how the answer should be reached.
    python evaluation/make_agent_questions.py
Written AFTER the knowledge base, with no knowledge-file edits made for these questions: a blind test of the agent."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import executor

Q = [
 # Contoso
 ("ct-01", "contoso", "Which channel had the highest sales in 2013, and what share of the year's sales did it make?",
  'EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Channel[ChannelName],"sales",SUM(Sales[SalesAmount])),Calendar[Year]=2013)', "Store; share = sales / year total"),
 ("ct-02", "contoso", "What was the gross margin percentage by product category in 2012?",
  'EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(ProductCategory[ProductCategory],"sales",SUM(Sales[SalesAmount]),"cost",SUM(Sales[TotalCost])),Calendar[Year]=2012)', "margin % = (sales - cost) / sales per category"),
 ("ct-03", "contoso", "Which 5 physical stores had the highest sales in 2013?",
  'EVALUATE TOPN(5,CALCULATETABLE(ADDCOLUMNS(VALUES(Stores[StoreName]),"sales",CALCULATE(SUM(Sales[SalesAmount]))),Calendar[Year]=2013,Stores[StoreType]="Store"),[sales],DESC)', "StoreType = Store excludes the online, reseller and catalog pseudo-stores"),
 ("ct-04", "contoso", "How did sales change from 2012 to 2013 for each product category, in percent?",
  'EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(ProductCategory[ProductCategory],Calendar[Year],"sales",SUM(Sales[SalesAmount])),Calendar[Year]>=2012,Calendar[Year]<=2013)', "percent change per category"),
 ("ct-05", "contoso", "What is the return rate by value for each sales channel across all the data?",
  'EVALUATE SUMMARIZECOLUMNS(Channel[ChannelName],"returns",SUM(Sales[ReturnAmount]),"sales",SUM(Sales[SalesAmount]))', "return rate = ReturnAmount / SalesAmount"),
 ("ct-06", "contoso", "Which three brands sold the most units in 2011?",
  'EVALUATE TOPN(3,CALCULATETABLE(ADDCOLUMNS(VALUES(Product[BrandName]),"units",CALCULATE(SUM(Sales[SalesQuantity]))),Calendar[Year]=2011),[units],DESC)', "units = SalesQuantity"),
 ("ct-07", "contoso", "How many customers made repeat purchases in 2013?", None, "MUST DECLINE: Contoso has no customer or order key; offer a closest alternative"),
 ("ct-08", "contoso", "What was the average monthly sales of the Online channel in 2013?",
  'EVALUATE CALCULATETABLE(ROW("sales",SUM(Sales[SalesAmount])),Channel[ChannelName]="Online",Calendar[Year]=2013)', "online sales 2013 / 12"),
 # AdventureWorks
 ("aw-01", "adventureworks", "What were total sales by sales territory group in 2018?",
  "EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS('Sales Territory'[Group],\"sales\",SUM(Sales[Sales Amount])),'Date'[Date]>=DATE(2018,1,1),'Date'[Date]<=DATE(2018,12,31))", "calendar year 2018 (bare year)"),
 ("aw-02", "adventureworks", "Which reseller business type has the highest margin percentage over all the data?",
  "EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Reseller[Business Type],\"sales\",SUM(Sales[Sales Amount]),\"cost\",SUM(Sales[Total Product Cost])),'Sales Order'[Channel]=\"Reseller\")", "margin % = (sales - cost) / sales per business type"),
 ("aw-03", "adventureworks", "How many distinct customers bought helmets in fiscal year 2019?",
  "EVALUATE CALCULATETABLE(ROW(\"customers\",DISTINCTCOUNT(Sales[CustomerKey])),Product[Subcategory]=\"Helmets\",'Date'[Fiscal Year]=\"FY2019\",Sales[CustomerKey]<>-1)", "customers = internet only (exclude CustomerKey -1)"),
 ("aw-04", "adventureworks", "What was the average order value of internet orders in 2019?",
  "EVALUATE CALCULATETABLE(ROW(\"sales\",SUM(Sales[Sales Amount]),\"orders\",DISTINCTCOUNT('Sales Order'[Sales Order])),'Sales Order'[Channel]=\"Internet\",'Date'[Date]>=DATE(2019,1,1),'Date'[Date]<=DATE(2019,12,31))", "sales / distinct orders, calendar 2019"),
 ("aw-05", "adventureworks", "Compare FY2018 and FY2019 sales for each bike subcategory, with the percent change.",
  "EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Product[Subcategory],'Date'[Fiscal Year],\"sales\",SUM(Sales[Sales Amount])),Product[Category]=\"Bikes\",'Date'[Fiscal Year]=\"FY2018\" || 'Date'[Fiscal Year]=\"FY2019\")", "percent change per subcategory"),
]
def cum80(rows, col=1):
    vals = sorted((r[col] for r in rows), reverse=True); tot = sum(vals); run = 0
    for i, v in enumerate(vals, 1):
        run += v
        if run >= 0.8 * tot:
            return i, len(vals)

STRETCH = [  # shapes the writer was never trained on: the analyst must request a plain table and finish in Python
 ("st-aw-01", "adventureworks", "How many products make up 80% of total sales?",
  "EVALUATE SUMMARIZECOLUMNS(Product[Product],\"sales\",SUM(Sales[Sales Amount]))", "ABC / concentration: sort products by sales, count until 80% of the total is reached", "cum80"),
 ("st-aw-02", "adventureworks", "How many internet customers ordered in every quarter of fiscal year 2019?",
  "EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Sales[CustomerKey],'Date'[Fiscal Quarter],\"s\",SUM(Sales[Sales Amount])),'Date'[Fiscal Year]=\"FY2019\",Sales[CustomerKey]<>-1)",
  "every-quarter shape: needs a customer-by-quarter table (verified: 3,251 customers in 1 quarter, 108 in 2, none in 4)", "allq"),
 ("st-aw-03", "adventureworks", "How many internet customers last ordered more than 365 days before 2020-06-15?",
  "EVALUATE ROW(\"n\",COUNTROWS(FILTER(ADDCOLUMNS(CALCULATETABLE(VALUES(Sales[CustomerKey]),Sales[CustomerKey]<>-1),\"last\",CALCULATE(MAX(Sales[OrderDateKey]))),[last]<20190616)))",
  "recency: last order before 2019-06-16 (uses Sales[OrderDateKey]: Date filters Sales one-way, so MAX of Date[Date] per customer is wrong)", None),
 ("st-ct-01", "contoso", "How many products make up 80% of 2012 sales?",
  "EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Product[ProductName],\"sales\",SUM(Sales[SalesAmount])),Calendar[Year]=2012)", "ABC / concentration on products in 2012", "cum80"),
]
Q = Q + [x[:5] + (x[5],) for x in STRETCH]
out = open(ROOT / "evaluation/agent_questions.jsonl", "w")
for qid, dom, question, dax, note, *post in [q + (None,) if len(q) == 5 else q for q in Q]:
    gold = None
    if dax:
        t = executor.run(dax, dataset=dom)
        gold = {"columns": t["columns"], "rows": t["rows"]}
        if post and post[0] == "allq":
            import collections
            q = collections.defaultdict(set)
            for k, fq, _ in t["rows"]:
                q[k].add(fq)
            gold = {"columns": ["customers_in_all_4_quarters"], "rows": [[sum(1 for v in q.values() if len(v) == 4)]]}
        if post and post[0] == "cum80":
            n, total = cum80(t["rows"])
            gold = {"columns": ["products_for_80pct", "all_products"], "rows": [[n, total]]}
    out.write(json.dumps({"id": qid, "domain": dom, "question": question, "gold_dax": dax, "gold": gold, "note": note}, ensure_ascii=False) + "\n")
    print(qid, dom, (gold or {}).get("rows", "DECLINE")[:3] if gold else "DECLINE")
