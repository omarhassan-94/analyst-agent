"""Batch 3 of the new question families: 14 co-purchase (products bought together) and 15 customer value (recency, VIP, RFM-style segments).
Same contract as builders2.py.
"""
import collections, datetime as D, itertools, statistics
import builders2 as B2
from builders import Ctx, record, block, say_filters, scope, dax_date, DIMS
from builders2 import traced, cust_set, exclude_text, rows_for, CUST
from builders3 import key_to_date
from reference import ROWS, where


def label_of(dim):
    return DIMS[dim][2]


def key_int(d):
    return d.year * 10000 + d.month * 100 + d.day


# ---------------------------------------------------------------- 14 co-purchase
def _order_sets(rows, dim):
    sets = collections.defaultdict(set)
    for r in rows:
        sets[r["order"]].add(r[dim])
    return sets


def co_purchase_pairs(dim, n, filters=(), names=None):
    """14a: the n pairs of product groups that appear together in the most orders."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    counts = collections.Counter()
    for items in _order_sets(rows, dim).values():
        for a, b in itertools.combinations(sorted(items), 2):
            counts[(a, b)] += 1
    ranked = sorted(counts.items(), key=lambda x: (-x[1], x[0] if isinstance(x[0], str) else x[0]))
    if len(ranked) < n or (len(ranked) > n and ranked[n - 1][1] == ranked[n][1]):
        return None
    col, order = ctx.d(dim), ctx.c("Sales Order", "Sales Order")
    lab = DIMS[dim][1]  # the pair labels are fixed text, not a column name
    base = f"CALCULATETABLE({ctx.t('Sales')}, {', '.join(ctx.treatas(filters))})" if filters else ctx.t("Sales")
    variables = [f"OrderItems = SUMMARIZE({base}, {order}, {col})",
                 f'FirstItem = SELECTCOLUMNS(OrderItems, "@Order", {order}, "First {lab}", {col})',
                 f'SecondItem = SELECTCOLUMNS(OrderItems, "@Order", {order}, "Second {lab}", {col})',
                 f"Together = FILTER(NATURALINNERJOIN(FirstItem, SecondItem), [First {lab}] < [Second {lab}])"]
    dax = ctx.query(f'TOPN(\n    {n},\n    GROUPBY(Together, [First {lab}], [Second {lab}], "Orders Together", SUMX(CURRENTGROUP(), 1)),\n    [Orders Together], DESC\n)', "[Orders Together] DESC", variables)
    s = scope(filters)
    cols = [f"First {lab}", f"Second {lab}", "Orders Together"]
    return record("summary", "co_purchase_pairs", ctx,
                  [f"Which {n} pairs of {label_of(dim)} values are bought together in the same order most often{s}?",
                   f"Show the top {n} {label_of(dim)} combinations that appear together in orders{s}.",
                   f"What do customers buy together? Give the {n} most common pairs of {label_of(dim)} in one order{s}."],
                  [f"Pair = two different {label_of(dim)} values in the same order", f"Top {n}"] + say_filters(filters), cols, "Orders Together descending", dax, cols,
                  [[a, b, c] for (a, b), c in ranked[:n]], ("cop", dim, n, sorted(filters)))


def companions(dim, item, n, filters=(), names=None):
    """14b: what else is in the orders that contain `item`."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    sets = _order_sets(rows, dim)
    base = [items for items in sets.values() if item in items]
    if len(base) < 100:
        return None
    counts = collections.Counter(v for items in base for v in items if v != item)
    ranked = sorted(counts.items(), key=lambda x: (-x[1], x[0] if isinstance(x[0], str) else x[0]))
    if len(ranked) < n or (len(ranked) > n and ranked[n - 1][1] == ranked[n][1]):
        return None
    col, order = ctx.d(dim), ctx.c("Sales Order", "Sales Order")
    lab, tr = ctx.label(dim), ctx.treatas(filters)
    variables = [f'ItemOrders = CALCULATETABLE(VALUES({order}), {", ".join([f"TREATAS({{ " + chr(34) + item + chr(34) + f" }}, {col})"] + tr)})']
    together = f'ADDCOLUMNS(VALUES({col}), "Orders Together", CALCULATE(DISTINCTCOUNT({order}), {", ".join(["TREATAS(ItemOrders, " + order + ")"] + tr)}))'
    inner = f'ADDCOLUMNS({together}, "Share of Orders", DIVIDE([Orders Together], COUNTROWS(ItemOrders)))'
    dax = ctx.query(f'TOPN(\n    {n},\n    FILTER({inner}, {col} <> "{item}" && NOT ISBLANK([Orders Together])),\n    [Orders Together], DESC\n)', "[Orders Together] DESC", variables)
    s = scope(filters)
    cols = [lab, "Orders Together", "Share of Orders"]
    return record("summary", "companions", ctx,
                  [f"What else is bought in the orders that contain {item}{s}? Show the top {n} {label_of(dim)} values.",
                   f"Which {n} {label_of(dim)} values most often share an order with {item}{s}, and in what share of those orders?",
                   f"For orders with {item}{s}, list the {n} most common other {label_of(dim)} values."],
                  [f"{label_of(dim).capitalize()} of the base orders = {item}", f"Companions = other {label_of(dim)} values in the same orders", f"Top {n}"] + say_filters(filters), cols,
                  "Orders Together descending", dax, cols, [[v, c, c / len(base)] for v, c in ranked[:n]], ("comp", dim, item, n, sorted(filters)))


def both_share(dim, a, b, filters=(), names=None):
    """14c: orders containing a, and how many of them also contain b."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    sets = _order_sets(rows, dim)
    oa = [i for i in sets.values() if a in i]
    both = [i for i in oa if b in i]
    if len(oa) < 100 or not both:
        return None
    col, order = ctx.d(dim), ctx.c("Sales Order", "Sales Order")
    tr = ctx.treatas(filters)
    t = lambda v: ", ".join([f'TREATAS({{ "{v}" }}, {col})'] + tr)
    variables = [f"OrdersA = CALCULATETABLE(VALUES({order}), {t(a)})", f"OrdersB = CALCULATETABLE(VALUES({order}), {t(b)})"]
    cols = [f"Orders with {a}", f"Orders with {a} and {b}", "Share"]
    dax = ctx.query(f'ROW(\n    "{cols[0]}", COUNTROWS(OrdersA),\n    "{cols[1]}", COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0,\n    "Share", DIVIDE(COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0, COUNTROWS(OrdersA))\n)', None, variables)
    s = scope(filters)
    return record("summary", "both_share", ctx,
                  [f"What share of the orders containing {a} also contain {b}{s}?",
                   f"How many orders include {a}{s}, and how many of those also include {b}?",
                   f"Of the orders with {a}{s}, count those that also have {b} and give the percentage."],
                  [f"{label_of(dim).capitalize()} A = {a}", f"{label_of(dim).capitalize()} B = {b}", "Both = the same order contains A and B"] + say_filters(filters), cols, None, dax, cols,
                  [[len(oa), len(both), len(both) / len(oa)]], ("both", dim, a, b, sorted(filters)))


def lift(dim, a, b, filters=(), names=None):
    """14d (held out): lift of a pair: (orders with both x all orders) / (orders with a x orders with b)."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    sets = _order_sets(rows, dim)
    na, nb = sum(a in i for i in sets.values()), sum(b in i for i in sets.values())
    both = sum(a in i and b in i for i in sets.values())
    if min(na, nb) < 100 or not both:
        return None
    col, order = ctx.d(dim), ctx.c("Sales Order", "Sales Order")
    tr = ctx.treatas(filters)
    t = lambda v: ", ".join([f'TREATAS({{ "{v}" }}, {col})'] + tr)
    variables = [f"AllOrders = CALCULATETABLE(VALUES({order}){''.join(', ' + x for x in tr)})", f"OrdersA = CALCULATETABLE(VALUES({order}), {t(a)})", f"OrdersB = CALCULATETABLE(VALUES({order}), {t(b)})"]
    cols = [f"Orders with {a}", f"Orders with {b}", "Orders with Both", "Lift"]
    dax = ctx.query(f'ROW(\n    "{cols[0]}", COUNTROWS(OrdersA),\n    "{cols[1]}", COUNTROWS(OrdersB),\n    "Orders with Both", COUNTROWS(INTERSECT(OrdersA, OrdersB)) + 0,\n'
                    f'    "Lift", DIVIDE(COUNTROWS(INTERSECT(OrdersA, OrdersB)) * COUNTROWS(AllOrders), COUNTROWS(OrdersA) * COUNTROWS(OrdersB))\n)', None, variables)
    s = scope(filters)
    return record("summary", "lift", ctx,
                  [f"What is the lift of {a} and {b}{s}: how much more often are they bought together than chance would suggest?",
                   f"Compute the lift for the pair {a} with {b}{s}, with the order counts.",
                   f"Are {a} and {b} bought together more than expected{s}? Give the lift and the counts."],
                  [f"{label_of(dim).capitalize()} A = {a}", f"{label_of(dim).capitalize()} B = {b}", "Lift = orders with both x all orders, divided by orders with A x orders with B"] + say_filters(filters),
                  cols, None, dax, cols, [[na, nb, both, both * len(sets) / (na * nb)]], ("lift", dim, a, b, sorted(filters)))


# ---------------------------------------------------------------- 15 customer value
def _last_orders(rows, asof):
    last = {}
    for r in rows:
        if r["date"] <= asof:
            last[r["customer"]] = max(last.get(r["customer"], r["date"]), r["date"])
    return last


def recency_top(asof, n, longest, names=None):
    """15a: the n customers longest (or most recently) since their last order, as of a date. Ties are broken by CustomerKey."""
    ctx = Ctx(names)
    last = _last_orders(CUST, asof)
    days = {c: (asof - d).days for c, d in last.items()}
    ranked = sorted(days.items(), key=lambda x: ((-x[1] if longest else x[1]), x[0]))
    if len(ranked) < n:
        return None
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    k = key_int(asof)
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1, {dk} <= {k}), "Days Since Last Order", '
                 f'DATEDIFF({key_to_date(f"CALCULATE(MAX({dk}), {dk} <= {k})")}, {dax_date(asof)}, DAY))']
    direction = "DESC" if longest else "ASC"
    dax = ctx.query(f"TOPN(\n    {n},\n    PerCustomer,\n    [Days Since Last Order], {direction},\n    {ck}, ASC\n)", f"[Days Since Last Order] {direction}, {ck}", variables)
    label = ctx.col_name("Sales", "CustomerKey")
    cols = [label, "Days Since Last Order"]
    word = "longest since their last order" if longest else "most recent last order"
    return record("summary", "recency_top", ctx,
                  [f"As of {asof.isoformat()}, which {n} customers have the {word}, and how many days ago was it?",
                   f"List the {n} customers with the {word} up to {asof.isoformat()}, with days since the last order.",
                   f"Rank customers by days since their last order as of {asof.isoformat()} and show the top {n} ({'longest' if longest else 'shortest'} first)."],
                  [f"As of {asof.isoformat()}", exclude_text(ctx), f"Days since last order = as-of date minus the customer's latest order date up to the as-of date", f"Top {n}, ties by {label} ascending"],
                  cols, f"Days Since Last Order {'descending' if longest else 'ascending'}, then {label}", dax, cols, [[c, d] for c, d in ranked[:n]],
                  ("rect", asof, n, longest))


def recency_bands(asof, edges, names=None):
    """15b: customers by how long ago they last ordered."""
    ctx = Ctx(names)
    last = _last_orders(CUST, asof)
    e1, e2, e3 = edges
    names_ = [f"0 to {e1} days", f"{e1 + 1} to {e2} days", f"{e2 + 1} to {e3} days", f"over {e3} days"]
    band = lambda d: names_[0] if d <= e1 else names_[1] if d <= e2 else names_[2] if d <= e3 else names_[3]
    hist = collections.Counter(band((asof - d).days) for d in last.values())
    if len(hist) < 3:
        return None
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    k = key_int(asof)
    days = f'DATEDIFF({key_to_date(f"CALCULATE(MAX({dk}), {dk} <= {k})")}, {dax_date(asof)}, DAY)'
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1, {dk} <= {k}), "@Days", {days})',
                 f'Banded = ADDCOLUMNS(PerCustomer, "Recency Band", SWITCH(TRUE(), [@Days] <= {e1}, "{names_[0]}", [@Days] <= {e2}, "{names_[1]}", [@Days] <= {e3}, "{names_[2]}", "{names_[3]}"))']
    dax = ctx.query('ADDCOLUMNS(\n    GROUPBY(Banded, [Recency Band], "Customers", SUMX(CURRENTGROUP(), 1)),\n    "Share of Customers", DIVIDE([Customers], COUNTROWS(PerCustomer))\n)', "[Customers] DESC", variables)
    total = sum(hist.values())
    cols = ["Recency Band", "Customers", "Share of Customers"]
    return record("summary", "recency_bands", ctx,
                  [f"As of {asof.isoformat()}, how many customers last ordered within {e1} days, {e1 + 1} to {e2}, {e2 + 1} to {e3}, and over {e3} days ago?",
                   f"Group customers by days since their last order as of {asof.isoformat()} (limits {e1}, {e2}, {e3}) and show the share of each group.",
                   f"Show customer recency bands as of {asof.isoformat()}: up to {e1} days, up to {e2}, up to {e3}, and older."],
                  [f"As of {asof.isoformat()}", exclude_text(ctx), f"Bands by days since last order: 0 to {e1}; {e1 + 1} to {e2}; {e2 + 1} to {e3}; over {e3}"], cols, "Customers descending", dax, cols,
                  [[k_, v, v / total] for k_, v in sorted(hist.items(), key=lambda x: -x[1])], ("recb", asof, tuple(edges)))


def _percentile(values, p):
    v = sorted(values)
    pos = (len(v) - 1) * p
    lo = int(pos)
    return v[lo] + (v[min(lo + 1, len(v) - 1)] - v[lo]) * (pos - lo)


def vip_customers(top_pct, min_orders, names=None):
    """15c: customers in the top x% by spend who also have at least `min_orders` orders."""
    ctx = Ctx(names)
    spend, orders = collections.defaultdict(float), collections.defaultdict(set)
    for r in CUST:
        spend[r["customer"]] += r["sales"]; orders[r["customer"]].add(r["order"])
    cut = _percentile(list(spend.values()), 1 - top_pct / 100)
    vip = [c for c in spend if spend[c] >= cut and len(orders[c]) >= min_orders]
    if not vip:
        return None
    ck, sa, order = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "Sales Amount"), ctx.c("Sales Order", "Sales Order")
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@Sales", CALCULATE(SUM({sa})), "@Orders", CALCULATE(DISTINCTCOUNT({order})))',
                 f"SpendCut = PERCENTILEX.INC(PerCustomer, [@Sales], {1 - top_pct / 100:.4g})",
                 f"Vip = FILTER(PerCustomer, [@Sales] >= SpendCut && [@Orders] >= {min_orders})"]
    dax = ctx.query('ROW(\n    "VIP Customers", COUNTROWS(Vip),\n    "VIP Sales", SUMX(Vip, [@Sales]),\n    "Share of Sales", DIVIDE(SUMX(Vip, [@Sales]), SUMX(PerCustomer, [@Sales]))\n)', None, variables)
    cols = ["VIP Customers", "VIP Sales", "Share of Sales"]
    total = sum(spend.values())
    return record("summary", "vip_customers", ctx,
                  [f"How many customers are in the top {top_pct}% by spend and have at least {min_orders} orders, and how much of our customer sales do they bring?",
                   f"Define VIPs as the top {top_pct}% of customers by sales with {min_orders}+ orders: count them and show their sales and share.",
                   f"Count the top-{top_pct}%-spend customers who ordered {min_orders} or more times, with their sales and share of all customer sales."],
                  [exclude_text(ctx), f"VIP = spend at or above the {100 - top_pct}th percentile of customer spend", f"VIP orders at least {min_orders}"], cols, None, dax, cols,
                  [[len(vip), sum(spend[c] for c in vip), sum(spend[c] for c in vip) / total]], ("vip", top_pct, min_orders))


def rfm_segments(asof, recent_days, names=None):
    """15d (held out): segment customers by recent / repeat / high value flags."""
    ctx = Ctx(names)
    last = _last_orders([r for r in CUST if r["date"] <= asof], asof)
    spend, orders = collections.defaultdict(float), collections.defaultdict(set)
    for r in CUST:
        if r["date"] <= asof:
            spend[r["customer"]] += r["sales"]; orders[r["customer"]].add(r["order"])
    median = statistics.median(spend.values())
    seg = collections.defaultdict(lambda: [0, 0.0])
    for c in spend:
        name = ("Recent" if (asof - last[c]).days <= recent_days else "Lapsing") + " / " + ("Repeat" if len(orders[c]) >= 2 else "One-time") + " / " + ("High value" if spend[c] >= median else "Low value")
        seg[name][0] += 1; seg[name][1] += spend[c]
    ck, dk, sa, order = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey"), ctx.c("Sales", "Sales Amount"), ctx.c("Sales Order", "Sales Order")
    k = key_int(asof)
    days = f'DATEDIFF({key_to_date(f"CALCULATE(MAX({dk}), {dk} <= {k})")}, {dax_date(asof)}, DAY)'
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1, {dk} <= {k}), "@Days", {days}, "@Orders", CALCULATE(DISTINCTCOUNT({order}), {dk} <= {k}), "@Sales", CALCULATE(SUM({sa}), {dk} <= {k}))',
                 "MedianLevel = MEDIANX(PerCustomer, [@Sales])",
                 f'Segmented = ADDCOLUMNS(PerCustomer, "Segment", IF([@Days] <= {recent_days}, "Recent", "Lapsing") & " / " & IF([@Orders] >= 2, "Repeat", "One-time") & " / " & IF([@Sales] >= MedianLevel, "High value", "Low value"))']
    dax = ctx.query('GROUPBY(\n    Segmented,\n    [Segment],\n    "Customers", SUMX(CURRENTGROUP(), 1),\n    "Total Sales", SUMX(CURRENTGROUP(), [@Sales])\n)', "[Customers] DESC", variables)
    cols = ["Segment", "Customers", "Total Sales"]
    return record("summary", "rfm_segments", ctx,
                  [f"As of {asof.isoformat()}, segment customers by recency (ordered within {recent_days} days), repeat buying (2+ orders) and value (at or above the median spend), and count each segment with its sales.",
                   f"Build a simple RFM segmentation as of {asof.isoformat()}: recent within {recent_days} days, repeat or one-time, high or low value against the median.",
                   f"Show customer segments (recent/lapsing, repeat/one-time, high/low value) as of {asof.isoformat()} with customers and sales per segment."],
                  [f"As of {asof.isoformat()}", exclude_text(ctx), f"Recent = last order within {recent_days} days", "Repeat = 2 or more orders", "High value = spend at or above the median customer spend"],
                  cols, "Customers descending", dax, cols, [[k_, v[0], v[1]] for k_, v in sorted(seg.items(), key=lambda x: (-x[1][0], x[0]))], ("rfm", asof, recent_days))


BUILDERS = ("co_purchase_pairs", "companions", "both_share", "lift", "recency_top", "recency_bands", "vip_customers", "rfm_segments")
for _n in BUILDERS:
    globals()[_n] = traced(globals()[_n])
