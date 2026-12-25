"""Build the Contoso benchmark: question + analyst-style request + DAX + an expected answer computed with pandas on the pulled raw data.
The expected answer never touches DAX. Three equal thirds (basic / summary / time). Benchmark only: never used for training.
Usage: python3 datagen/contoso_gen.py   -> data/contoso/bench.jsonl
"""
import json, pathlib, random, calendar
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
DF = pd.read_pickle(ROOT / "data" / "contoso" / "flat.pkl")
rng = random.Random(11)

# dim key -> (frame column, DAX reference, table to clear for shares, plain-English label, output label)
DIMS = {
    "category": ("ProductCategory", "ProductCategory[ProductCategory]", "ProductCategory", "product category", "Product Category"),
    "subcategory": ("ProductSubcategory", "ProductSubcategory[ProductSubcategory]", "ProductSubcategory", "product subcategory", "Product Subcategory"),
    "brand": ("BrandName", "'Product'[BrandName]", "'Product'", "brand", "Brand"),
    "class": ("ClassName", "'Product'[ClassName]", "'Product'", "product class", "Product Class"),
    "channel": ("ChannelName", "Channel[ChannelName]", "Channel", "sales channel", "Sales Channel"),
    "continent": ("ContinentName", "Geography[ContinentName]", "Geography", "continent", "Continent"),
    "country": ("RegionCountryName", "Geography[RegionCountryName]", "Geography", "country", "Country"),
    "storetype": ("StoreType", "Stores[StoreType]", "Stores", "store type", "Store Type"),
    "year": ("Year", "'Calendar'[Year]", "'Calendar'", "year", "Year"),
}
SAME_FAMILY = [{"category", "subcategory"}, {"continent", "country"}, {"brand", "class"}]
# filter kind -> (frame column, DAX ref, request label, phrase)
FILT = {
    "year": ("Year", "'Calendar'[Year]", "Year", "in {v}"),
    "country": ("RegionCountryName", "Geography[RegionCountryName]", "Country", "in {v}"),
    "continent": ("ContinentName", "Geography[ContinentName]", "Continent", "in {v}"),
    "category": ("ProductCategory", "ProductCategory[ProductCategory]", "Product category", "for the {v} category"),
    "channel": ("ChannelName", "Channel[ChannelName]", "Sales channel", "through the {v} channel"),
    "brand": ("BrandName", "'Product'[BrandName]", "Brand", "for the {v} brand"),
    "class": ("ClassName", "'Product'[ClassName]", "Product class", "for {v}-class products"),
}
# measure key -> (name, DAX body, frame column, plain label, source columns)
M = {
    "sales": ("Sales Amount", "SUM(Sales[SalesAmount])", "SalesAmount", "sales amount", ["Sales[SalesAmount]"]),
    "cost": ("Total Cost", "SUM(Sales[TotalCost])", "TotalCost", "total cost", ["Sales[TotalCost]"]),
    "margin": ("Margin", "SUM(Sales[SalesAmount]) - SUM(Sales[TotalCost])", "Margin", "margin", ["Sales[SalesAmount]", "Sales[TotalCost]"]),
    "qty": ("Units Sold", "SUM(Sales[SalesQuantity])", "SalesQuantity", "units sold", ["Sales[SalesQuantity]"]),
    "returns": ("Return Amount", "SUM(Sales[ReturnAmount])", "ReturnAmount", "return amount", ["Sales[ReturnAmount]"]),
    "discount": ("Discount Amount", "SUM(Sales[DiscountAmount])", "DiscountAmount", "discount amount", ["Sales[DiscountAmount]"]),
}
DISTRACTORS = ["Sales[UnitPrice]", "Sales[UnitCost]", "Sales[DiscountQuantity]", "Sales[ReturnQuantity]", "'Product'[Manufacturer]", "Stores[EmployeeCount]",
               "Stores[SellingAreaSize]", "Promotion[PromotionName]", "'Calendar'[DayOfWeekName]", "'Product'[UnitPrice]", "Geography[GeographyType]"]
MONTHS = [calendar.month_name[i] for i in range(13)]
RECORDS = []


def ref(k): return f"[{M[k][0]}]"
def tbl(c): return c.split("[")[0].strip("'")
def val(frame, k): return float(frame[M[k][2]].sum())
def apply(frame, filters):
    for k, v in filters:
        frame = frame[frame[FILT[k][0]] == v]
    return frame
def lit(v): return str(v) if isinstance(v, (int,)) else '"' + str(v).replace('"', '""') + '"'
def booleans(filters): return [f"{FILT[k][1]} = {lit(v)}" for k, v in filters]
def treatas(filters): return [f"TREATAS({{{lit(v)}}}, {FILT[k][1]})" for k, v in filters]
def say(filters): return "".join(" " + FILT[k][3].format(v=v) for k, v in filters)
def say_list(filters): return [f"{FILT[k][2]} = {v}" for k, v in filters]
def define(ms): return "DEFINE\n" + "\n".join(f"    MEASURE Sales[{M[k][0]}] = {M[k][1]}" for k in ms) + "\n"
def pick(seq): return rng.choice(seq)


def compatible(dim, filters):
    return not any(k == dim or any({k, dim} <= fam for fam in SAME_FAMILY) for k, _ in filters)


def rand_filters(avoid=(), n=None):
    pool = {"year": [2011, 2012, 2013], "country": ["United States", "Germany", "France", "China", "United Kingdom", "Japan", "Canada"],
            "continent": ["North America", "Europe", "Asia"], "category": sorted(DF["ProductCategory"].unique()), "channel": sorted(DF["ChannelName"].unique()),
            "brand": ["Contoso", "Fabrikam", "Litware", "Adventure Works", "Proseware"], "class": ["Economy", "Regular", "Deluxe"]}
    n = rng.choice([0, 1, 1, 2]) if n is None else n
    out = []
    for k in rng.sample(list(pool), len(pool)):
        if len(out) >= n: break
        if k in avoid or any(k == a or any({k, a} <= fam for fam in SAME_FAMILY) for a, _ in out): continue
        out.append((k, rng.choice(pool[k])))
    return out


def add(level, kind, question, cols, filters_text, outputs, sort, dax, gold, measures_used=()):
    if not gold or len(gold) > 100:
        return False
    cols = list(dict.fromkeys(cols))
    extra = [c for c in rng.sample(DISTRACTORS, rng.choice([0, 1, 2, 3])) if c not in cols]
    allcols = cols + extra
    rng.shuffle(allcols)
    tables = list(dict.fromkeys(["Sales"] + [tbl(c) for c in allcols]))
    rec = {"id": f"contoso-{len(RECORDS) + 1:04d}", "level": level, "kind": kind, "question": question,
           "request": {"request": question, "tables": tables, "columns": allcols, "measures": [], "filters": filters_text, "output_columns": outputs, "sort": sort},
           "dax": dax, "gold_result": {"columns": outputs, "rows": gold}, "source": "contoso_template", "verified": False}
    RECORDS.append(rec)
    return True


def filter_cols(filters): return [FILT[k][1].replace("'Calendar'", "Calendar").replace("'Product'", "Product") for k, _ in filters]
def dim_col(d): return DIMS[d][1].replace("'Calendar'", "Calendar").replace("'Product'", "Product")
def mcols(*ms): return [c for k in ms for c in M[k][4]]


# ------------------------------------------------------------------ BASIC
def b_total():
    ms = rng.sample(list(M), rng.choice([1, 1, 2])); f = rand_filters()
    fr = apply(DF, f)
    exprs = [f'"{M[k][0]}", CALCULATE({ref(k)}{"".join(", " + b for b in booleans(f))})' if f else f'"{M[k][0]}", {ref(k)}' for k in ms]
    dax = define(ms) + "EVALUATE\nROW(\n    " + ",\n    ".join(exprs) + "\n)"
    what = " and ".join(M[k][3] for k in ms)
    q = pick([f"What was the total {what}{say(f)}?", f"Give me the {what}{say(f)}.", f"How much {what} was there{say(f)}?"]).replace("  ", " ")
    return add("basic", "total", q, mcols(*ms) + filter_cols(f), say_list(f), [M[k][0] for k in ms], None, dax, [[val(fr, k) for k in ms]])


def b_by_dim():
    d = pick(["category", "subcategory", "brand", "class", "channel", "continent", "country", "storetype", "year"]); k = pick(list(M)); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    fr = apply(DF, f); g = fr.groupby(DIMS[d][0])[M[k][2]].sum()
    order = pick(["dim", "value"])
    gold = [[a, float(b)] for a, b in g.items()]
    gold.sort(key=(lambda r: str(r[0])) if order == "dim" else (lambda r: -r[1]))
    col = DIMS[d][1]
    args = [col] + treatas(f) + [f'"{M[k][0]}", {ref(k)}']
    dax = define([k]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + "\n)\nORDER BY " + (col if order == "dim" else f"[{M[k][0]}] DESC")
    q = pick([f"Show {M[k][3]} by {DIMS[d][3]}{say(f)}.", f"What is the {M[k][3]} for each {DIMS[d][3]}{say(f)}?", f"Break down {M[k][3]}{say(f)} per {DIMS[d][3]}."])
    return add("basic", "by_dim", q, [dim_col(d)] + mcols(k) + filter_cols(f), say_list(f), [DIMS[d][4], M[k][0]], f"by {DIMS[d][3]}" if order == "dim" else f"{M[k][0]} descending", dax, gold)


def b_top_n(bottom=False):
    d = pick(["subcategory", "brand", "country", "category", "channel", "continent"]); k = pick(["sales", "margin", "qty", "returns", "cost"]); n = rng.choice([3, 5]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    g = apply(DF, f).groupby(DIMS[d][0])[M[k][2]].sum().sort_values(ascending=bottom)
    if len(g) <= n + 1 or abs(g.iloc[n - 1] - g.iloc[n]) < 1e-6: return False
    gold = [[a, float(b)] for a, b in g.iloc[:n].items()]
    col = DIMS[d][1]
    args = [col] + treatas(f) + [f'"{M[k][0]}", {ref(k)}']
    dax = define([k]) + f"EVALUATE\nTOPN(\n    {n},\n    SUMMARIZECOLUMNS(\n        " + ",\n        ".join(args) + f"\n    ),\n    [{M[k][0]}], {'ASC' if bottom else 'DESC'}\n)\nORDER BY [{M[k][0]}] {'ASC' if bottom else 'DESC'}"
    word = "bottom" if bottom else "top"
    q = pick([f"Which are the {word} {n} {DIMS[d][3]} values by {M[k][3]}{say(f)}?", f"List the {word} {n} {DIMS[d][3]} entries by {M[k][3]}{say(f)}.", f"Show the {n} {DIMS[d][3]} values with the {'lowest' if bottom else 'highest'} {M[k][3]}{say(f)}."])
    return add("basic", "bottom_n" if bottom else "top_n", q, [dim_col(d)] + mcols(k) + filter_cols(f), say_list(f) + [f"{word.title()} {n}"], [DIMS[d][4], M[k][0]], f"{M[k][0]} {'ascending' if bottom else 'descending'}", dax, gold)


def b_lookup():
    from contoso_load import load
    _, prod, stores = load()
    if rng.random() < 0.6:
        r = prod.sample(1, random_state=rng.randint(0, 10**6)).iloc[0]; field = pick([("UnitPrice", "ListPrice", "unit price"), ("UnitCost", "ListCost", "unit cost")])
        dax = f"EVALUATE\nSELECTCOLUMNS(\n    FILTER('Product', 'Product'[ProductName] = {lit(r['ProductName'])}),\n    \"{field[2].title()}\", 'Product'[{field[0]}]\n)"
        return add("basic", "lookup", f"What is the {field[2]} of {r['ProductName']}?", [f"Product[ProductName]", f"Product[{field[0]}]"], [f"Product name = {r['ProductName']}"], [field[2].title()], None, dax, [[float(r[field[1]])]])
    r = stores.sample(1, random_state=rng.randint(0, 10**6)).iloc[0]; field = pick([("EmployeeCount", "employee count", "How many employees work at"), ("SellingAreaSize", "selling area size", "What is the selling area size of")])
    dax = f"EVALUATE\nSELECTCOLUMNS(\n    FILTER(Stores, Stores[StoreName] = {lit(r['StoreName'])}),\n    \"{field[1].title()}\", Stores[{field[0]}]\n)"
    return add("basic", "lookup", f"{field[2]} {r['StoreName']}?", ["Stores[StoreName]", f"Stores[{field[0]}]"], [f"Store name = {r['StoreName']}"], [field[1].title()], None, dax, [[float(r[field[0]])]])


# ------------------------------------------------------------------ SUMMARY
def s_share():
    d = pick(["category", "channel", "continent", "brand", "class", "subcategory", "storetype"]); k = pick(["sales", "margin", "qty", "returns"]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    fr = apply(DF, f); g = fr.groupby(DIMS[d][0])[M[k][2]].sum(); tot = g.sum()
    gold = sorted([[a, float(b), float(b / tot)] for a, b in g.items()], key=lambda r: -r[1])
    col, tab = DIMS[d][1], DIMS[d][2]
    denom = f"CALCULATE({ref(k)}, REMOVEFILTERS({tab}){''.join(', ' + b for b in booleans(f))})"
    args = [col] + treatas(f) + [f'"{M[k][0]}", {ref(k)}', f'"Share of Total", DIVIDE({ref(k)}, {denom})']
    dax = define([k]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + f"\n)\nORDER BY [{M[k][0]}] DESC"
    q = pick([f"What share of {M[k][3]}{say(f)} does each {DIMS[d][3]} account for?", f"Show each {DIMS[d][3]}'s {M[k][3]} and its percentage of the total{say(f)}.", f"How is {M[k][3]}{say(f)} split across {DIMS[d][3]} values, as a share of the total?"])
    return add("summary", "share", q, [dim_col(d)] + mcols(k) + filter_cols(f), say_list(f), [DIMS[d][4], M[k][0], "Share of Total"], f"{M[k][0]} descending", dax, gold)


def s_margin_table():
    d = pick(["category", "brand", "channel", "country", "subcategory", "class"]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    g = apply(DF, f).groupby(DIMS[d][0])[["SalesAmount", "TotalCost", "Margin"]].sum()
    gold = sorted([[a, float(r.SalesAmount), float(r.TotalCost), float(r.Margin), float(r.Margin / r.SalesAmount)] for a, r in g.iterrows() if r.SalesAmount], key=lambda r: -r[3])
    col = DIMS[d][1]
    args = [col] + treatas(f) + ['"Sales Amount", [Sales Amount]', '"Total Cost", [Total Cost]', '"Margin", [Margin]', '"Margin %", DIVIDE([Margin], [Sales Amount])']
    dax = define(["sales", "cost", "margin"]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + "\n)\nORDER BY [Margin] DESC"
    q = pick([f"For each {DIMS[d][3]}{say(f)}, show sales, cost, margin and margin percentage.", f"Give me a margin table by {DIMS[d][3]}{say(f)}: sales, cost, margin and margin %.", f"Profitability by {DIMS[d][3]}{say(f)}: sales, total cost, margin and margin rate."])
    return add("summary", "margin_table", q, [dim_col(d)] + mcols("sales", "cost") + filter_cols(f), say_list(f), [DIMS[d][4], "Sales Amount", "Total Cost", "Margin", "Margin %"], "Margin descending", dax, gold)


def s_rate():
    d = pick(["category", "brand", "channel", "country", "subcategory", "continent"]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    which = pick([("returns", "Return Rate", "return rate", "return amount as a share of sales"), ("discount", "Discount Rate", "discount rate", "discount amount as a share of sales")])
    g = apply(DF, f).groupby(DIMS[d][0])[[M[which[0]][2], "SalesAmount"]].sum()
    gold = sorted([[a, float(r.iloc[0]), float(r.SalesAmount), float(r.iloc[0] / r.SalesAmount)] for a, r in g.iterrows() if r.SalesAmount], key=lambda r: -r[3])
    col = DIMS[d][1]
    args = [col] + treatas(f) + [f'"{M[which[0]][0]}", {ref(which[0])}', '"Sales Amount", [Sales Amount]', f'"{which[1]}", DIVIDE({ref(which[0])}, [Sales Amount])']
    dax = define([which[0], "sales"]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + f"\n)\nORDER BY [{which[1]}] DESC"
    q = pick([f"What is the {which[2]} for each {DIMS[d][3]}{say(f)}?", f"Rank {DIMS[d][3]} values by {which[2]} ({which[3]}){say(f)}.", f"Show {M[which[0]][3]}, sales and the {which[2]} per {DIMS[d][3]}{say(f)}."])
    return add("summary", which[1].lower().replace(" ", "_"), q, [dim_col(d)] + mcols(which[0], "sales") + filter_cols(f), say_list(f), [DIMS[d][4], M[which[0]][0], "Sales Amount", which[1]], f"{which[1]} descending", dax, gold)


def s_top_per_group():
    outer, inner = pick([("category", "brand"), ("continent", "category"), ("channel", "category"), ("category", "subcategory"), ("country", "category")]); k = pick(["sales", "margin", "qty"]); n = rng.choice([1, 2]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(outer, [x]) and compatible(inner, [x])]
    fr = apply(DF, f); gold = []
    for o, sub in fr.groupby(DIMS[outer][0]):
        r = sub.groupby(DIMS[inner][0])[M[k][2]].sum().sort_values(ascending=False)
        if len(r) > n and abs(r.iloc[n - 1] - r.iloc[n]) < 1e-6: return False
        gold += [[o, a, float(b)] for a, b in r.iloc[:n].items()]
    oc, ic, nm = DIMS[outer][1], DIMS[inner][1], M[k][0]
    outer_t = f"CALCULATETABLE(VALUES({oc}){''.join(', ' + t for t in treatas(f))})" if f else f"VALUES({oc})"
    inner_t = f"CALCULATETABLE(ADDCOLUMNS(VALUES({ic}), \"{nm}\", {ref(k)}){''.join(', ' + t for t in treatas(f))})" if f else f"ADDCOLUMNS(VALUES({ic}), \"{nm}\", {ref(k)})"
    dax = define([k]) + f"EVALUATE\nGENERATE(\n    {outer_t},\n    TOPN({n}, FILTER({inner_t}, NOT ISBLANK([{nm}])), [{nm}], DESC)\n)\nORDER BY {oc}, [{nm}] DESC"
    q = pick([f"For each {DIMS[outer][3]}, which {n if n > 1 else ''} {DIMS[inner][3]} {'values lead' if n > 1 else 'leads'} in {M[k][3]}{say(f)}?".replace("  ", " "), f"Within every {DIMS[outer][3]}, rank {DIMS[inner][3]} by {M[k][3]} and keep the top {n}{say(f)}."])
    return add("summary", "top_per_group", q, [dim_col(outer), dim_col(inner)] + mcols(k) + filter_cols(f), say_list(f) + [f"Top {n} per {DIMS[outer][3]}"], [DIMS[outer][4], DIMS[inner][4], nm], f"{DIMS[outer][4]}, then {nm} descending", dax, gold)


def s_monthly_avg():
    d = pick(["category", "channel", "continent", "brand", "class"]); k = pick(["sales", "margin", "qty"]); y = pick([2011, 2012, 2013]); f = [x for x in rand_filters(n=rng.choice([0, 1]), avoid=("year",)) if compatible(d, [x])] + [("year", y)]
    fr = apply(DF, f); mon = fr.groupby([DIMS[d][0], "Month"])[M[k][2]].sum().reset_index()
    gold = sorted([[a, float(s[M[k][2]].mean())] for a, s in mon.groupby(DIMS[d][0])], key=lambda r: -r[1])
    col = DIMS[d][1]; nm = f"Average Monthly {M[k][0]}"
    args = [col] + treatas(f) + [f'"{nm}", AVERAGEX(VALUES(\'Calendar\'[MonthOfYear]), {ref(k)})']
    dax = define([k]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + f"\n)\nORDER BY [{nm}] DESC"
    q = pick([f"What was the average monthly {M[k][3]} for each {DIMS[d][3]}{say(f)}?", f"Show the monthly average of {M[k][3]} per {DIMS[d][3]}{say(f)}."])
    return add("summary", "monthly_avg", q, [dim_col(d), "Calendar[MonthOfYear]"] + mcols(k) + filter_cols(f), say_list(f), [DIMS[d][4], nm], f"{nm} descending", dax, gold)


def s_count_above():
    d = pick(["country", "subcategory", "brand", "category"]); k = pick(["sales", "margin", "qty"]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    g = apply(DF, f).groupby(DIMS[d][0])[M[k][2]].sum().sort_values()
    if len(g) < 5: return False
    i = rng.randint(len(g) // 4, 3 * len(g) // 4)
    th = round(float((g.iloc[i - 1] + g.iloc[i]) / 2), -3 if k != "qty" else -2) or 1
    if any(abs(x - th) < 1e-6 for x in g): return False
    n = int((g > th).sum()); col = DIMS[d][1]; nm = f"Number of {DIMS[d][4]} Values"
    summarized = "SUMMARIZECOLUMNS(" + ", ".join([col] + treatas(f) + [f'"v", {ref(k)}']) + ")"
    dax = define([k]) + f"EVALUATE\nROW(\n    \"{nm}\", COUNTROWS(FILTER({summarized}, [v] > {th:.0f}))\n)"
    q = pick([f"How many {DIMS[d][3]} values had {M[k][3]} above {th:,.0f}{say(f)}?", f"Count the {DIMS[d][3]} entries whose {M[k][3]}{say(f)} exceeded {th:,.0f}."])
    return add("summary", "count_above", q, [dim_col(d)] + mcols(k) + filter_cols(f), say_list(f) + [f"{M[k][0]} > {th:,.0f}"], [nm], None, dax, [[n]])


def s_concentration():
    d = pick(["country", "subcategory", "brand", "category"]); k = pick(["sales", "margin"]); n = rng.choice([2, 3]); f = [x for x in rand_filters(n=rng.choice([0, 1])) if compatible(d, [x])]
    g = apply(DF, f).groupby(DIMS[d][0])[M[k][2]].sum().sort_values(ascending=False)
    if len(g) <= n + 1 or abs(g.iloc[n - 1] - g.iloc[n]) < 1e-6: return False
    col = DIMS[d][1]; nm = f"Top {n} Share"
    summarized = "SUMMARIZECOLUMNS(" + ", ".join([col] + treatas(f) + [f'"v", {ref(k)}']) + ")"
    dax = define([k]) + f"EVALUATE\nVAR T = {summarized}\nVAR TopRows = TOPN({n}, T, [v], DESC)\nRETURN ROW(\"{nm}\", DIVIDE(SUMX(TopRows, [v]), SUMX(T, [v])))"
    q = pick([f"What share of {M[k][3]}{say(f)} comes from the top {n} {DIMS[d][3]} values?", f"How concentrated is {M[k][3]}{say(f)}: what percentage do the {n} biggest {DIMS[d][3]} values contribute?"])
    return add("summary", "concentration", q, [dim_col(d)] + mcols(k) + filter_cols(f), say_list(f) + [f"Top {n}"], [nm], None, dax, [[float(g.iloc[:n].sum() / g.sum())]])


# ------------------------------------------------------------------ TIME
def prev_month(y, m): return (y - 1, 12) if m == 1 else (y, m - 1)
def prev_quarter(y, q): return (y - 1, 4) if q == 1 else (y, q - 1)


def t_compare(unit):
    k = pick(["sales", "margin", "qty", "returns"]); f = rand_filters(n=rng.choice([0, 1]), avoid=("year",))
    if unit == "month":
        y, m = pick([2011, 2012, 2013]), rng.randint(1, 12)
        if (y, m) == (2011, 1): return False
        py, pm = prev_month(y, m); cur_sel, prv_sel = [("Year", y), ("Month", m)], [("Year", py), ("Month", pm)]
        cond = lambda yy, mm: [f"'Calendar'[Year] = {yy}", f"'Calendar'[MonthOfYear] = {mm}"]
        a, b = f"{MONTHS[m]} {y}", f"{MONTHS[pm]} {py}"; cols = ["Calendar[Year]", "Calendar[MonthOfYear]"]
    else:
        y, qn = pick([2011, 2012, 2013]), rng.randint(1, 4)
        if (y, qn) == (2011, 1): return False
        py, pq = prev_quarter(y, qn); cur_sel, prv_sel = [("Year", y), ("Quarter", qn)], [("Year", py), ("Quarter", pq)]
        cond = lambda yy, qq: [f"'Calendar'[Year] = {yy}", f"'Calendar'[QuarterOfYear] = {qq}"]
        a, b = f"Q{qn} {y}", f"Q{pq} {py}"; cols = ["Calendar[Year]", "Calendar[QuarterOfYear]"]
    fr = apply(DF, f)
    sel = lambda s: fr[(fr[s[0][0]] == s[0][1]) & (fr[s[1][0]] == s[1][1])]
    cur, prv = val(sel(cur_sel), k), val(sel(prv_sel), k)
    if not prv: return False
    bf = "".join(", " + b_ for b_ in booleans(f))
    dax = define([k]) + f"EVALUATE\nVAR Cur = CALCULATE({ref(k)}, {', '.join(cond(y, m if unit == 'month' else qn))}{bf})\nVAR Prev = CALCULATE({ref(k)}, {', '.join(cond(py, pm if unit == 'month' else pq))}{bf})\nRETURN ROW(\"Current\", Cur, \"Previous\", Prev, \"Change\", Cur - Prev, \"Growth %\", DIVIDE(Cur - Prev, Prev))"
    q = pick([f"Compare {M[k][3]} in {a} with {b}{say(f)}.", f"How did {M[k][3]} in {a} change versus {b}{say(f)}?", f"Show {M[k][3]} for {a} against {b}{say(f)}, with the change and growth rate."])
    return add("time", f"compare_{unit}", q, cols + mcols(k) + filter_cols(f), say_list(f) + [f"Current = {a}", f"Previous = {b}"], ["Current", "Previous", "Change", "Growth %"], None, dax, [[cur, prv, cur - prv, (cur - prv) / prv]])


def t_yoy():
    d = pick(["category", "channel", "continent", "brand", "class"]); k = pick(["sales", "margin", "qty"]); y = pick([2012, 2013]); f = [x for x in rand_filters(n=rng.choice([0, 1]), avoid=("year",)) if compatible(d, [x])]
    fr = apply(DF, f); c = fr[fr.Year == y].groupby(DIMS[d][0])[M[k][2]].sum(); p = fr[fr.Year == y - 1].groupby(DIMS[d][0])[M[k][2]].sum()
    gold = [[a, float(c.get(a)) if a in c else None, float(p.get(a)) if a in p else None, float((c[a] - p[a]) / p[a]) if a in c and a in p and p[a] else None] for a in sorted(set(c.index) | set(p.index))]
    gold.sort(key=lambda r: str(r[0]))
    col = DIMS[d][1]
    args = [col] + treatas(f) + [f'"{y}", CALCULATE({ref(k)}, \'Calendar\'[Year] = {y})', f'"{y - 1}", CALCULATE({ref(k)}, \'Calendar\'[Year] = {y - 1})',
                                  f'"Growth %", DIVIDE(CALCULATE({ref(k)}, \'Calendar\'[Year] = {y}) - CALCULATE({ref(k)}, \'Calendar\'[Year] = {y - 1}), CALCULATE({ref(k)}, \'Calendar\'[Year] = {y - 1}))']
    dax = define([k]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + f"\n)\nORDER BY {col}"
    q = pick([f"Compare {M[k][3]} in {y} with {y - 1} for each {DIMS[d][3]}{say(f)}, with the growth rate.", f"Year over year: how did {M[k][3]} per {DIMS[d][3]} change from {y - 1} to {y}{say(f)}?"])
    return add("time", "compare_year_by_dim", q, [dim_col(d), "Calendar[Year]"] + mcols(k) + filter_cols(f), say_list(f) + [f"Years = {y} and {y - 1}"], [DIMS[d][4], str(y), str(y - 1), "Growth %"], f"by {DIMS[d][3]}", dax, gold)


def t_series(mode):
    k = pick(["sales", "margin", "qty"]); y = pick([2012, 2013] if mode in ("prev_year",) else [2011, 2012, 2013]); f = rand_filters(n=rng.choice([0, 1]), avoid=("year",))
    fr = apply(DF, f); mon = fr.groupby(["Year", "Month"])[M[k][2]].sum(); key = lambda yy, mm: (yy, mm)
    start, end = f"DATE({y}, 1, 1)", f"DATE({y}, 12, 31)"
    nm = M[k][0]; date = "'Calendar'[DateKey]"
    args = ["'Calendar'[Year]", "'Calendar'[MonthOfYear]", f"DATESBETWEEN({date}, {start}, {end})"] + treatas(f) + [f'"{nm}", {ref(k)}']
    months = [(y, m) for m in range(1, 13)]
    shift = lambda yy, mm, n: ((yy * 12 + mm - 1 - n) // 12, (yy * 12 + mm - 1 - n) % 12 + 1)
    if mode in ("prev_month", "prev_year"):
        unit, n, label = ("MONTH", 1, "Previous Month") if mode == "prev_month" else ("YEAR", 12, "Previous Year")
        before = f"CALCULATE({ref(k)}, DATEADD({date}, -1, {unit}), REMOVEFILTERS('Calendar'))"
        args += [f'"{label}", {before}', f'"Growth %",\n        VAR PreviousValue = {before}\n        RETURN DIVIDE({ref(k)} - PreviousValue, PreviousValue)']
        gold = []
        for ym in months:
            cur, prv = mon.get(ym), mon.get(shift(*ym, n))
            if cur is None and prv is None: continue
            gold.append([ym[0], ym[1], None if cur is None else float(cur), None if prv is None else float(prv), None if (prv is None or not prv) else float(((cur or 0) - prv) / prv)])
        if all(r[3] is None for r in gold): return False
        outs = ["Year", "Month", nm, label, "Growth %"]; short = "month-over-month" if n == 1 else "year-over-year"
        q = pick([f"Show monthly {M[k][3]} for {y} with {short} growth{say(f)}.", f"For each month of {y}, compare {M[k][3]} to the {label.lower()}{say(f)}."]); extra = [f"Previous = {label.lower()}"]
    elif mode == "rolling3":
        label = "Rolling 3M Average"
        args += [f'"{label}", CALCULATE(AVERAGEX(VALUES(\'Calendar\'[MonthOfYear]), {ref(k)}), DATESINPERIOD({date}, MAX({date}), -3, MONTH), REMOVEFILTERS(\'Calendar\'))']
        gold = []
        for ym in months:
            vals = [float(mon[x]) for x in (shift(*ym, i) for i in range(3)) if x in mon.index]
            cur = mon.get(ym)
            if cur is None and not vals: continue
            gold.append([ym[0], ym[1], None if cur is None else float(cur), sum(vals) / len(vals) if vals else None])
        outs = ["Year", "Month", nm, label]
        q = pick([f"Show monthly {M[k][3]} for {y} with a 3-month rolling average{say(f)}.", f"Smooth {M[k][3]} over 3 months for {y}{say(f)}, keeping the monthly value too."]); extra = ["Window = current month and 2 before"]
    else:
        label = "Year to Date"
        args += [f'"{label}", TOTALYTD({ref(k)}, {date})']
        gold = []
        for ym in months:
            cur = mon.get(ym); run = float(sum(mon.get((y, mm), 0) for mm in range(1, ym[1] + 1)))
            if cur is None and not run: continue
            gold.append([ym[0], ym[1], None if cur is None else float(cur), run])
        outs = ["Year", "Month", nm, label]
        q = pick([f"Show monthly {M[k][3]} for {y} with the year-to-date running total{say(f)}.", f"For {y}, list each month's {M[k][3]} and how it accumulates over the year{say(f)}."]); extra = ["Calendar year"]
    dax = define([k]) + "EVALUATE\nSUMMARIZECOLUMNS(\n    " + ",\n    ".join(args) + "\n)\nORDER BY 'Calendar'[Year], 'Calendar'[MonthOfYear]"
    return add("time", "series_" + mode, q, ["Calendar[Year]", "Calendar[MonthOfYear]", "Calendar[DateKey]"] + mcols(k) + filter_cols(f), say_list(f) + [f"Date from {y}-01-01 to {y}-12-31"] + extra, outs, "by month", dax, gold)


PLAN = {
    "basic": [(b_total, 8), (b_by_dim, 9), (b_top_n, 8), (lambda: b_top_n(True), 3), (b_lookup, 5)],
    "summary": [(s_share, 7), (s_margin_table, 4), (s_rate, 5), (s_top_per_group, 4), (s_monthly_avg, 3), (s_count_above, 5), (s_concentration, 5)],
    "time": [(lambda: t_compare("month"), 6), (lambda: t_compare("quarter"), 5), (t_yoy, 6), (lambda: t_series("prev_month"), 4), (lambda: t_series("prev_year"), 4), (lambda: t_series("rolling3"), 4), (lambda: t_series("ytd"), 4)],
}


def main():
    import sys; sys.path.insert(0, str(ROOT / "adapter" / "datagen"))
    for level, items in PLAN.items():
        for fn, n in items:
            made, tries = 0, 0
            while made < n and tries < 400:
                tries += 1
                made += bool(fn())
            print(level, getattr(fn, "__name__", "lambda"), made, "/", n, flush=True)
    seen, out = set(), []
    for r in RECORDS:  # no duplicate questions
        if r["question"] not in seen:
            seen.add(r["question"]); out.append(r)
    for i, r in enumerate(out, 1): r["id"] = f"contoso-{i:04d}"
    path = ROOT / "data" / "contoso" / "bench.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    import collections
    print(len(out), dict(collections.Counter(r["level"] for r in out)), dict(collections.Counter(r["kind"] for r in out)))


if __name__ == "__main__":
    main()
