"""Batch 4b: new shapes for partly trained families: concentration (3), variance (7), ratios (9), repeat (10), margin change (19, discount data is all zero so only margin).
Same contract as builders2.py.
"""
import collections, datetime as D, math, statistics
import builders2 as B2
from builders import Ctx, record, block, say_filters, scope, dax_date, DIMS
from builders2 import traced, exclude_text, rows_for, CUST, in_period
from builders3 import key_to_date
from reference import ROWS, where


def _label(dim):
    return DIMS[dim][2]


# ---------------------------------------------------------------- 3 concentration
def top_share(pct, filters=(), names=None):
    """3a: share of customer sales from the top pct% of customers."""
    ctx, rows = Ctx(names), rows_for(filters)
    spend = collections.defaultdict(float)
    for r in rows:
        spend[r["customer"]] += r["sales"]
    vals = sorted(spend.values(), reverse=True)
    n = -(-len(vals) * pct // 100)
    if len(vals) < 50 or abs(vals[n - 1] - vals[n]) < 1e-6:
        return None
    ck, sa = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "Sales Amount")
    tr = ctx.treatas(filters)
    inner = ", ".join([f"VALUES({ck})", f"{ck} <> -1"] + tr)
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE({inner}), "@Sales", CALCULATE(SUM({sa}){"".join(", " + t for t in tr)}))',
                 f"KeepCount = ROUNDUP(DIVIDE(COUNTROWS(PerCustomer) * {pct}, 100), 0)", "TopCustomers = TOPN(KeepCount, PerCustomer, [@Sales], DESC)"]
    cols = ["Top Customers", "Top Customers Sales", "Share of Sales"]
    dax = ctx.query('ROW(\n    "Top Customers", COUNTROWS(TopCustomers),\n    "Top Customers Sales", SUMX(TopCustomers, [@Sales]),\n    "Share of Sales", DIVIDE(SUMX(TopCustomers, [@Sales]), SUMX(PerCustomer, [@Sales]))\n)', None, variables)
    s = scope(filters)
    total = sum(vals)
    return record("summary", "top_share", ctx,
                  [f"What share of customer sales comes from the top {pct}% of customers{s}?",
                   f"How concentrated are customer sales{s}? Show the sales and share from the top {pct}% of customers.",
                   f"The top {pct}% of customers by sales bring how much of the total{s}?"],
                  [exclude_text(ctx), f"Top {pct}% of customers = the first {pct}% by total sales, rounded up to whole customers"] + say_filters(filters), cols, None, dax, cols,
                  [[n, sum(vals[:n]), sum(vals[:n]) / total]], ("tops", pct, sorted(filters)))


def _cumulative(rows):
    sales = collections.defaultdict(float)
    for r in rows:
        sales[r["product"]] += r["sales"]
    items = sorted(((k, v) for k, v in sales.items() if v > 0), key=lambda x: -x[1])
    total = sum(v for _, v in items)
    before, acc = [], 0.0
    for _, v in items:
        before.append(acc / total); acc += v
    vals = [v for _, v in items]
    if len(items) < 10 or any(abs(a - b) < 1e-6 for a, b in zip(vals, vals[1:])):
        return None
    return items, total, before


def _cum_vars(ctx, filters):
    prod, sa = ctx.d("product"), ctx.c("Sales", "Sales Amount")
    tr = ctx.treatas(filters)
    base = f"CALCULATETABLE(VALUES({prod}){''.join(', ' + t for t in tr)})" if tr else f"VALUES({prod})"
    return [f'PerProduct = FILTER(ADDCOLUMNS({base}, "@Sales", CALCULATE(SUM({sa}){"".join(", " + t for t in tr)})), [@Sales] > 0)',
            "TotalSales = SUMX(PerProduct, [@Sales])",
            'Ranked = ADDCOLUMNS(PerProduct, "@Before", VAR s = [@Sales] RETURN DIVIDE(SUMX(FILTER(PerProduct, [@Sales] > s), [@Sales]), TotalSales))']


def products_to_share(pct, filters=(), names=None):
    """3b: how many products make up pct% of sales."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    cum = _cumulative(rows)
    if cum is None:
        return None
    items, total, before = cum
    need = sum(b < pct / 100 for b in before)
    if any(abs(b - pct / 100) < 1e-6 for b in before):
        return None
    cols = ["Products Needed", "Total Products"]
    dax = ctx.query(f'ROW(\n    "Products Needed", COUNTROWS(FILTER(Ranked, [@Before] < {pct / 100})),\n    "Total Products", COUNTROWS(Ranked)\n)', None, _cum_vars(ctx, filters))
    s = scope(filters)
    return record("summary", "products_to_share", ctx,
                  [f"How many products does it take to reach {pct}% of sales{s}?",
                   f"What is the smallest number of top-selling products that make up {pct}% of total sales{s}?",
                   f"Count the products that generate the first {pct}% of sales{s}, and the total number of products sold."],
                  [f"Rank products by total sales descending", f"A product counts if the sales of the products ranked above it are below {pct}% of the total"] + say_filters(filters), cols, None, dax, cols,
                  [[need, len(items)]], ("p2s", pct, sorted(filters)))


def abc_counts(a, b, filters=(), names=None):
    """3c (held out): ABC classes by cumulative sales: A reaches a%, B the next up to b%, C the rest."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    cum = _cumulative(rows)
    if cum is None:
        return None
    items, total, before = cum
    if any(abs(x - t) < 1e-6 for x in before for t in (a / 100, b / 100)):
        return None
    cls = lambda x: "A" if x < a / 100 else "B" if x < b / 100 else "C"
    agg = collections.defaultdict(lambda: [0, 0.0])
    for (k, v), x in zip(items, before):
        agg[cls(x)][0] += 1; agg[cls(x)][1] += v
    variables = _cum_vars(ctx, filters) + [f'Classed = ADDCOLUMNS(Ranked, "Class", IF([@Before] < {a / 100}, "A", IF([@Before] < {b / 100}, "B", "C")))']
    cols = ["Class", "Products", "Sales"]
    dax = ctx.query('GROUPBY(\n    Classed,\n    [Class],\n    "Products", SUMX(CURRENTGROUP(), 1),\n    "Sales", SUMX(CURRENTGROUP(), [@Sales])\n)', "[Class]", variables)
    s = scope(filters)
    return record("summary", "abc_counts", ctx,
                  [f"Classify products into A, B and C by cumulative sales (A up to {a}%, B up to {b}%, C the rest){s}, with the number of products and sales in each class.",
                   f"ABC analysis of products by sales{s}: A covers the first {a}% of sales, B the next up to {b}%, C the remainder.",
                   f"How many products fall in class A, B and C{s} (cut-offs {a}% and {b}% of cumulative sales)?"],
                  ["Rank products by total sales descending", f"Class A if the sales ranked above are below {a}% of total; B if below {b}%; otherwise C"] + say_filters(filters), cols, "Class", dax, cols,
                  [[k, agg[k][0], agg[k][1]] for k in sorted(agg)], ("abc", a, b, sorted(filters)))


# ---------------------------------------------------------------- 7 variance vs own average
def months_above_std(k, filters=(), names=None):
    """7a (held out): months whose sales are above the monthly average plus k standard deviations."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    m = collections.defaultdict(float)
    for r in rows:
        m[r["month"]] += r["sales"]
    vals = list(m.values())
    if len(vals) < 12:
        return None
    thr = statistics.mean(vals) + k * statistics.stdev(vals)
    hit = [(mk, v) for mk, v in sorted(m.items()) if v > thr]
    if not hit or any(abs(v - thr) < 1e-3 for v in vals):
        return None
    mk, sa = ctx.c("Date", "MonthKey"), ctx.c("Sales", "Sales Amount")
    tr = ctx.treatas(filters)
    base = f"CALCULATETABLE(VALUES({mk}){''.join(', ' + t for t in tr)})" if tr else f"VALUES({mk})"
    variables = [f'PerMonth = FILTER(ADDCOLUMNS({base}, "Total Sales", CALCULATE(SUM({sa}){"".join(", " + t for t in tr)})), NOT ISBLANK([Total Sales]))',
                 f"Threshold = AVERAGEX(PerMonth, [Total Sales]) + {k} * STDEVX.S(PerMonth, [Total Sales])"]
    dax = ctx.query("FILTER(PerMonth, [Total Sales] > Threshold)", f"{mk}", variables)
    s = scope(filters)
    return record("summary", "months_above_std", ctx,
                  [f"Which months had sales more than {k} standard deviations above the monthly average{s}?",
                   f"List the months whose total sales exceed the average month by more than {k} standard deviations{s}.",
                   f"Find unusually strong months{s}: sales above the average plus {k} standard deviations."],
                  ["Monthly total sales for every month with sales", f"Threshold = average of monthly sales + {k} x sample standard deviation"] + say_filters(filters), ["MonthKey", "Total Sales"], "MonthKey", dax,
                  ["MonthKey", "Total Sales"], [[a, b] for a, b in hit], ("mstd", k, sorted(filters)))


# ---------------------------------------------------------------- 9 ratios
def _upo(kind, dim, filters, names):
    """9a: units per order by a dimension (also used for 'items per order')."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    g = collections.defaultdict(lambda: [0, set()])
    for r in rows:
        g[r[dim]][0] += r["qty"]; g[r[dim]][1].add(r["order"])
    out = sorted(((k, q, len(o), q / len(o)) for k, (q, o) in g.items()), key=lambda x: x[3], reverse=True)
    if len(out) < 2 or any(abs(a[3] - b[3]) < 1e-9 for a, b in zip(out, out[1:])):
        return None
    col, qty, order = ctx.d(dim), ctx.c("Sales", "Order Quantity"), ctx.c("Sales Order", "Sales Order")
    args = [col] + ctx.treatas(filters) + [f'"Units Sold", SUM({qty})', f'"Orders", DISTINCTCOUNT({order})', f'"Units per Order", DIVIDE(SUM({qty}), DISTINCTCOUNT({order}))']
    dax = ctx.query(block("SUMMARIZECOLUMNS", args), "[Units per Order] DESC")
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Units Sold", "Orders", "Units per Order"]
    word = "units" if kind == "units_per_order" else "items"
    return record("summary", kind, ctx,
                  [f"How many {word} are in an average order, by {_label(dim)}{s}?",
                   f"Show {word} per order for each {_label(dim)}{s}, highest first.",
                   f"Compare the average number of {word} per order across {_label(dim)} values{s}."],
                  [f"{word.capitalize()} per order = units sold divided by number of orders", f"Group by {label}"] + say_filters(filters), cols, "Units per Order descending", dax, cols,
                  [list(x) for x in out], (kind, dim, sorted(filters)))


def units_per_order(dim, filters=(), names=None):
    return _upo("units_per_order", dim, filters, names)


def items_per_order(dim, filters=(), names=None):
    """9c (held out): the same ratio asked as items per order."""
    return _upo("items_per_order", dim, filters, names)


def revenue_per_customer(dim, filters=(), names=None):
    """9b: sales per customer by a dimension, internet customers only."""
    ctx, rows = Ctx(names), rows_for(filters)
    g = collections.defaultdict(lambda: [0.0, set()])
    for r in rows:
        g[r[dim]][0] += r["sales"]; g[r[dim]][1].add(r["customer"])
    out = sorted(((k, s_, len(c), s_ / len(c)) for k, (s_, c) in g.items()), key=lambda x: x[3], reverse=True)
    if len(out) < 2 or any(abs(a[3] - b[3]) < 1e-6 for a, b in zip(out, out[1:])):
        return None
    col, sa, ck = ctx.d(dim), ctx.c("Sales", "Sales Amount"), ctx.c("Sales", "CustomerKey")
    args = [col] + ctx.treatas(filters) + [f"{ck} <> -1", f'"Total Sales", SUM({sa})', f'"Customers", DISTINCTCOUNT({ck})', f'"Sales per Customer", DIVIDE(SUM({sa}), DISTINCTCOUNT({ck}))']
    dax = ctx.query("CALCULATETABLE(\n    " + block("SUMMARIZECOLUMNS", args[:-4] + args[-3:]).replace(chr(10), chr(10) + "    ") + f",\n    {ck} <> -1\n)", "[Sales per Customer] DESC")
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Total Sales", "Customers", "Sales per Customer"]
    return record("summary", "revenue_per_customer", ctx,
                  [f"What are the average sales per customer by {_label(dim)}{s}?",
                   f"Show revenue per customer for each {_label(dim)}{s}, highest first.",
                   f"Rank {_label(dim)} values by sales per customer{s}."],
                  [exclude_text(ctx), "Sales per customer = total sales divided by distinct customers", f"Group by {label}"] + say_filters(filters), cols, "Sales per Customer descending", dax, cols,
                  [list(x) for x in out], ("rpc", dim, sorted(filters)))


# ---------------------------------------------------------------- 10 repeat
def _per_customer(rows):
    d = collections.defaultdict(lambda: {"orders": set(), "dates": set(), "country": None})
    for r in rows:
        c = d[r["customer"]]
        c["orders"].add(r["order"]); c["dates"].add(r["date"]); c["country"] = r["customer_country"]
    return d


def second_order_by_country(names=None):
    """10a: share of customers with 2 or more orders, per customer country."""
    ctx, d = Ctx(names), _per_customer(CUST)
    g = collections.defaultdict(lambda: [0, 0])
    for c in d.values():
        g[c["country"]][0] += 1; g[c["country"]][1] += len(c["orders"]) >= 2
    out = sorted(((k, a, b, b / a) for k, (a, b) in g.items()), key=lambda x: -x[3])
    if any(abs(a[3] - b[3]) < 1e-9 for a, b in zip(out, out[1:])):
        return None
    ck, cc, order = ctx.c("Sales", "CustomerKey"), ctx.c("Customer", "Country-Region"), ctx.c("Sales Order", "Sales Order")
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(SUMMARIZE(Sales, {ck}, {cc}), {ck} <> -1), "@Orders", CALCULATE(DISTINCTCOUNT({order})))']
    body = ('ADDCOLUMNS(\n    GROUPBY(PerCustomer, ' + cc + ', "Customers", SUMX(CURRENTGROUP(), 1), "Repeat Customers", SUMX(CURRENTGROUP(), IF([@Orders] >= 2, 1, 0))),\n'
            '    "Repeat Rate", DIVIDE([Repeat Customers], [Customers])\n)')
    dax = ctx.query(body, "[Repeat Rate] DESC", variables)
    label = ctx.col_name("Customer", "Country-Region")
    cols = [label, "Customers", "Repeat Customers", "Repeat Rate"]
    return record("summary", "second_order_by_country", ctx,
                  ["What share of customers placed a second order, by customer country?",
                   "For each customer country, how many customers ordered at least twice and what is the repeat rate?",
                   "Show the repeat purchase rate (2 or more orders) per customer country, best first."],
                  [exclude_text(ctx), "Repeat customer = 2 or more distinct orders", f"Group by {label}"], cols, "Repeat Rate descending", dax, cols,
                  [list(x) for x in out], ("2nd",))


def repeat_by_first_year(names=None):
    """10b: repeat rate by the fiscal year of the customer's first order."""
    ctx, d = Ctx(names), _per_customer(CUST)
    g = collections.defaultdict(lambda: [0, 0])
    for c in d.values():
        f = min(c["dates"]); fy = f"FY{f.year + (f.month >= 7)}"
        g[fy][0] += 1; g[fy][1] += len(c["orders"]) >= 2
    out = sorted((k, a, b, b / a) for k, (a, b) in g.items())
    ck, dk, order = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey"), ctx.c("Sales Order", "Sales Order")
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@First", CALCULATE(MIN({dk})), "@Orders", CALCULATE(DISTINCTCOUNT({order})))',
                 'Tagged = ADDCOLUMNS(PerCustomer, "First Order FY", "FY" & (INT([@First] / 10000) + IF(MOD(INT([@First] / 100), 100) >= 7, 1, 0)))']
    body = ('ADDCOLUMNS(\n    GROUPBY(Tagged, [First Order FY], "Customers", SUMX(CURRENTGROUP(), 1), "Repeat Customers", SUMX(CURRENTGROUP(), IF([@Orders] >= 2, 1, 0))),\n'
            '    "Repeat Rate", DIVIDE([Repeat Customers], [Customers])\n)')
    dax = ctx.query(body, "[First Order FY]", variables)
    cols = ["First Order FY", "Customers", "Repeat Customers", "Repeat Rate"]
    return record("summary", "repeat_by_first_year", ctx,
                  ["What share of customers who first ordered in each fiscal year went on to order again?",
                   "Group customers by the fiscal year of their first order and show how many placed 2 or more orders.",
                   "Repeat rate by acquisition fiscal year: customers, repeat customers and rate."],
                  [exclude_text(ctx), "First order = the customer's earliest OrderDateKey", "Repeat customer = 2 or more distinct orders", "Fiscal year starts 1 July"], cols, "First Order FY", dax, cols,
                  [list(x) for x in out], ("rfy",))


def repeat_within_days(n, names=None):
    """10c (held out): customers who ordered again, on a later day, within n days of their first order."""
    ctx, d = Ctx(names), _per_customer(CUST)
    tot = hit = 0
    for c in d.values():
        ds = sorted(c["dates"]); tot += 1
        hit += len(ds) > 1 and (ds[1] - ds[0]).days <= n
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    variables = [
                 f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@First", CALCULATE(MIN({dk})))',
                 f'Gaps = ADDCOLUMNS(PerCustomer, "@Gap", VAR f = [@First] VAR nx = CALCULATE(MIN({dk}), {dk} > f) RETURN IF(ISBLANK(nx), BLANK(), DATEDIFF({key_to_date("f")}, {key_to_date("nx")}, DAY)))']
    cols = ["Customers", f"Reordered within {n} Days", "Rate"]
    dax = ctx.query(f'ROW(\n    "Customers", COUNTROWS(Gaps),\n    "{cols[1]}", COUNTROWS(FILTER(Gaps, NOT ISBLANK([@Gap]) && [@Gap] <= {n})) + 0,\n    "Rate", DIVIDE(COUNTROWS(FILTER(Gaps, NOT ISBLANK([@Gap]) && [@Gap] <= {n})) + 0, COUNTROWS(Gaps))\n)', None, variables)
    return record("summary", "repeat_within_days", ctx,
                  [f"What share of customers placed another order within {n} days of their first order?",
                   f"How many customers came back within {n} days after their first order, and what is that share of all customers?",
                   f"Measure quick repeat buying: customers whose next order day is within {n} days of the first."],
                  [exclude_text(ctx), "First order = the customer's earliest order date", f"Next order = the earliest order date after the first order date", f"Within {n} days = next minus first is at most {n}"], cols, None, dax, cols,
                  [[tot, hit, hit / tot]], ("rwd", n))


# ---------------------------------------------------------------- 19 margin change
def margin_change(dim, p0, p1, names=None):
    """19a (held out): margin percentage in two fiscal years and the change in points, by a dimension."""
    ctx = Ctx(names)
    out = []
    for k in sorted({r[dim] for r in ROWS}):
        vals = []
        for p in (p0, p1):
            rs = [r for r in ROWS if r[dim] == k and in_period(r, p)]
            s = sum(r["sales"] for r in rs)
            vals.append((s - sum(r["cost"] for r in rs)) / s if s else None)
        if vals[0] is None and vals[1] is None:
            continue
        if None in vals:
            return None
        out.append((k, vals[0], vals[1], vals[1] - vals[0]))
    out.sort(key=lambda x: x[3])
    if len(out) < 3 or any(abs(a[3] - b[3]) < 1e-9 for a, b in zip(out, out[1:])):
        return None
    col, sa, cs, fy = ctx.d(dim), ctx.c("Sales", "Sales Amount"), ctx.c("Sales", "Total Product Cost"), ctx.c("Date", "Fiscal Year")
    mg = lambda p: f'CALCULATE(DIVIDE(SUM({sa}) - SUM({cs}), SUM({sa})), {fy} = "{p[1]}")'
    variables = [f'PerGroup = ADDCOLUMNS(VALUES({col}), "Margin % {p0[1]}", {mg(p0)}, "Margin % {p1[1]}", {mg(p1)})']
    body = f'FILTER(\n    ADDCOLUMNS(PerGroup, "Change in Points", [Margin % {p1[1]}] - [Margin % {p0[1]}]),\n    NOT ISBLANK([Margin % {p0[1]}]) && NOT ISBLANK([Margin % {p1[1]}])\n)'
    dax = ctx.query(body, "[Change in Points]", variables)
    label = ctx.label(dim)
    cols = [label, f"Margin % {p0[1]}", f"Margin % {p1[1]}", "Change in Points"]
    return record("summary", "margin_change", ctx,
                  [f"How did the margin percentage change by {_label(dim)} from {p0[1]} to {p1[1]}? Show the biggest erosion first.",
                   f"Compare margin % in {p0[1]} and {p1[1]} for each {_label(dim)} and rank by the change.",
                   f"Where did margin erode most between {p0[1]} and {p1[1]}, by {_label(dim)}?"],
                  ["Margin % = (sales - product cost) / sales", f"Change in points = margin % {p1[1]} minus margin % {p0[1]}", f"Group by {label}"], cols, "Change in Points ascending", dax, cols,
                  [list(x) for x in out], ("mch", dim, p0, p1))


for _n in ("top_share", "products_to_share", "abc_counts", "months_above_std", "units_per_order", "items_per_order", "revenue_per_customer", "second_order_by_country",
           "repeat_by_first_year", "repeat_within_days", "margin_change"):
    globals()[_n] = traced(globals()[_n])
