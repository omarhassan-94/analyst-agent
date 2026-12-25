"""Batch 2 of the new question families: 16 time gaps, 17 distributions, 6 run rate.
Same contract as builders2.py. Notes on the data: every shipped order ships 7 days after the order and is due 10 days after, orders placed
after about 2020-06-08 have not shipped yet (blank ship date), so ship-time questions are about mechanics and unshipped counts, not variation.
"""
import calendar, collections, datetime as D, statistics
import builders2 as B2
from builders import Ctx, record, block, say_filters, scope, dax_date
from builders2 import traced, cust_set, period_conds, exclude_text, period_words, rows_for, CUST
from reference import ROWS, group, where

DATA_END = D.date(2020, 6, 15)


def key_to_date(x):
    """DAX: an integer yyyymmdd as a date."""
    return f"DATE(INT({x} / 10000), MOD(INT({x} / 100), 100), MOD({x}, 100))"


def window(a, b):
    return ("cal", a, b)


def rows_between(rows, a, b):
    return [r for r in rows if a <= r["date"] <= b]


def say_window(a, b):
    return f"from {a.isoformat()} to {b.isoformat()}"


# ---------------------------------------------------------------- 16 time gaps
def ship_days(dim, filters=(), names=None):
    """16a: average days from order to ship, and the orders not shipped yet, per dimension."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    col = ctx.d(dim)
    sk, ok = ctx.c("Sales", "ShipDateKey"), ctx.c("Sales", "OrderDateKey")
    order = ctx.c("Sales Order", "Sales Order")
    out = []
    for (k,), rs in sorted(group(rows, dim).items(), key=lambda x: str(x[0])):
        shipped = [(r["ship"] - r["date"]).days for r in rs if r["ship"]]
        if not shipped:
            continue
        out.append([k, statistics.mean(shipped), len({r["order"] for r in rs if r["ship"] is None})])
    if not out or len(out) > 60:
        return None
    avg = f"AVERAGEX(FILTER({ctx.t('Sales')}, NOT ISBLANK({sk})), DATEDIFF({key_to_date(ok)}, {key_to_date(sk)}, DAY))"
    args = [col] + ctx.treatas(filters) + [f'"Average Days to Ship", {avg}', f'"Unshipped Orders", CALCULATE(DISTINCTCOUNT({order}), {sk} = BLANK()) + 0']
    dax = ctx.query("FILTER(\n" + block("SUMMARIZECOLUMNS", args) + ",\n    NOT ISBLANK([Average Days to Ship])\n)", col)
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Average Days to Ship", "Unshipped Orders"]
    return record("summary", "ship_days", ctx,
                  [f"By {B_label(dim)}, how many days does it take on average to ship an order, and how many orders have not shipped yet{s}?",
                   f"Show the average order-to-ship time and the count of unshipped orders per {B_label(dim)}{s}.",
                   f"What is the typical days from order date to ship date for each {B_label(dim)}, plus orders still waiting to ship{s}?"],
                  ["Days to ship = ship date minus order date, for shipped lines", "Unshipped = no ship date"] + say_filters(filters), cols, f"by {label}", dax, cols, out,
                  ("shipd", dim, sorted(filters)))


def B_label(dim):
    from builders import DIMS
    return DIMS[dim][2]


def unshipped_orders(dim, filters=(), names=None):
    """16b: orders with no ship date yet, per dimension, with their share of all orders."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, sk, order = ctx.d(dim), ctx.c("Sales", "ShipDateKey"), ctx.c("Sales Order", "Sales Order")
    out = []
    for (k,), rs in sorted(group(rows, dim).items(), key=lambda x: str(x[0])):
        total, un = len({r["order"] for r in rs}), len({r["order"] for r in rs if r["ship"] is None})
        out.append([k, un, un / total])
    if not out or len(out) > 60 or all(o[1] == 0 for o in out):
        return None
    args = [col] + ctx.treatas(filters) + [f'"Unshipped Orders", CALCULATE(DISTINCTCOUNT({order}), {sk} = BLANK()) + 0',
                                           f'"Share of Orders", DIVIDE(CALCULATE(DISTINCTCOUNT({order}), {sk} = BLANK()) + 0, DISTINCTCOUNT({order}))']
    dax = ctx.query("FILTER(\n" + block("SUMMARIZECOLUMNS", args) + ",\n    NOT ISBLANK([Share of Orders])\n)", col)
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Unshipped Orders", "Share of Orders"]
    return record("summary", "unshipped_orders", ctx,
                  [f"How many orders have not shipped yet by {B_label(dim)}, and what share of orders is that{s}?",
                   f"Count the orders still waiting to ship for each {B_label(dim)}{s}, with the share of all orders.",
                   f"Per {B_label(dim)}{s}, which orders have no ship date yet? Give the count and percentage."],
                  ["Unshipped = no ship date"] + say_filters(filters), cols, f"by {label}", dax, cols, out, ("unship", dim, sorted(filters)))


def order_gaps(by_country=False, names=None):
    """16c (held out): average days between a customer's consecutive order days."""
    ctx = Ctx(names)
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    dates = collections.defaultdict(set)
    country = {}
    for r in CUST:
        dates[r["customer"]].add(r["date"]); country[r["customer"]] = r["customer_country"]
    gaps = {c: [(b - a).days for a, b in zip(sorted(d), sorted(d)[1:])] for c, d in dates.items() if len(d) > 1}
    if not gaps:
        return None
    gap_expr = (f"AVERAGEX(\n            OrderDays,\n            VAR d = {dk}\n            VAR prev = MAXX(FILTER(OrderDays, {dk} < d), {dk})\n"
                f"            RETURN IF(ISBLANK(prev), BLANK(), DATEDIFF({key_to_date('prev')}, {key_to_date('d')}, DAY))\n        )")
    per_customer = (f'ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@Days", CALCULATE(DISTINCTCOUNT({dk})), '
                    f'"@GapSum", VAR OrderDays = CALCULATETABLE(VALUES({dk})) RETURN SUMX(OrderDays, VAR d = {dk} VAR prev = MAXX(FILTER(OrderDays, {dk} < d), {dk}) '
                    f'RETURN IF(ISBLANK(prev), 0, DATEDIFF({key_to_date("prev")}, {key_to_date("d")}, DAY))))')
    variables = [f"PerCustomer = FILTER({per_customer}, [@Days] > 1)"]
    if not by_country:
        allg = [g for v in gaps.values() for g in v]
        dax = ctx.query('ROW(\n    "Customers with Repeat Orders", COUNTROWS(PerCustomer),\n    "Average Days Between Orders", DIVIDE(SUMX(PerCustomer, [@GapSum]), SUMX(PerCustomer, [@Days] - 1))\n)', None, variables)
        out, cols, sort = [[len(gaps), sum(allg) / len(allg)]], ["Customers with Repeat Orders", "Average Days Between Orders"], None
    else:
        cc = ctx.c("Customer", "Country-Region")
        per = collections.defaultdict(list)
        for c, g in gaps.items():
            per[country[c]] += g
        out = [[k, sum(1 for c in gaps if country[c] == k), sum(v) / len(v)] for k, v in sorted(per.items())]
        body = (f'FILTER(\n    GENERATE(\n        VALUES({cc}),\n        VAR Mine = FILTER(PerCustomer, TRUE())\n        RETURN ROW("Customers with Repeat Orders", COUNTROWS(Mine), '
                f'"Average Days Between Orders", DIVIDE(SUMX(Mine, [@GapSum]), SUMX(Mine, [@Days] - 1)))\n    ),\n    [Customers with Repeat Orders] > 0\n)')
        # per country: the customer rows already carry the country through the relationship
        per_c = per_customer.replace(f"CALCULATETABLE(VALUES({ck}), {ck} <> -1)", f"CALCULATETABLE(VALUES({ck}), {ck} <> -1)")
        body = (f'FILTER(\n    GENERATE(\n        VALUES({cc}),\n        VAR Mine = FILTER({per_customer}, [@Days] > 1)\n'
                f'        RETURN ROW("Customers with Repeat Orders", COUNTROWS(Mine), "Average Days Between Orders", DIVIDE(SUMX(Mine, [@GapSum]), SUMX(Mine, [@Days] - 1)))\n    ),\n    [Customers with Repeat Orders] > 0\n)')
        dax = ctx.query(body, cc)
        label = ctx.label("customer_country")
        cols, sort = [label, "Customers with Repeat Orders", "Average Days Between Orders"], f"by {label}"
    return record("summary", "order_gaps", ctx,
                  ["What is the average number of days between a customer's consecutive orders" + (", by customer country?" if by_country else "?"),
                   "How long do customers typically wait between orders" + (" in each customer country?" if by_country else "?"),
                   "Average gap in days between repeat orders" + (" per customer country." if by_country else ".")],
                  ["Gap = days between two consecutive order days of the same customer", "Only customers with more than one order day", exclude_text(ctx)], cols, sort, dax, cols, out, ("gaps", by_country))


def longest_gaps(n, names=None):
    """16d (held out): the n customers with the longest wait between two consecutive order days."""
    ctx = Ctx(names)
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    dates = collections.defaultdict(set)
    for r in CUST:
        dates[r["customer"]].add(r["date"])
    best = {c: max((b - a).days for a, b in zip(sorted(d), sorted(d)[1:])) for c, d in dates.items() if len(d) > 1}
    ranked = sorted(best.items(), key=lambda x: (-x[1], x[0]))
    if len(ranked) <= n or ranked[n - 1][1] == ranked[n][1]:
        return None
    gap = (f"MAXX(OrderDays, VAR d = {dk} VAR prev = MAXX(FILTER(OrderDays, {dk} < d), {dk}) "
           f"RETURN IF(ISBLANK(prev), 0, DATEDIFF({key_to_date('prev')}, {key_to_date('d')}, DAY)))")
    inner = f'ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "Longest Gap in Days", VAR OrderDays = CALCULATETABLE(VALUES({dk})) RETURN {gap})'
    dax = ctx.query(f"TOPN(\n    {n},\n    {inner},\n    [Longest Gap in Days], DESC\n)", "[Longest Gap in Days] DESC")
    label = ctx.col_name("Sales", "CustomerKey")
    return record("summary", "longest_gaps", ctx,
                  [f"Which {n} customers waited the longest between two consecutive orders, and how many days?",
                   f"List the {n} customers with the biggest gap between orders.",
                   f"Top {n} customers by their longest wait between two order days."],
                  ["Gap = days between two consecutive order days of the same customer", exclude_text(ctx), f"Top {n}"], [label, "Longest Gap in Days"],
                  "Longest Gap in Days descending", dax, [label, "Longest Gap in Days"], [[c, g] for c, g in ranked[:n]], ("lgap", n))


# ---------------------------------------------------------------- 17 distributions
def orders_per_customer(cap, filters=(), names=None):
    """17a: how many customers placed 1, 2, ... `cap` or more orders."""
    ctx, rows = Ctx(names), rows_for(filters)
    ck, order = ctx.c("Sales", "CustomerKey"), ctx.c("Sales Order", "Sales Order")
    counts = collections.defaultdict(set)
    for r in rows:
        counts[r["customer"]].add(r["order"])
    hist = collections.Counter(min(len(v), cap) for v in counts.values())
    if len(hist) < 2:
        return None
    tr = ctx.treatas(filters)
    inner = ", ".join([f"VALUES({ck})", f"{ck} <> -1"] + tr)
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE({inner}), "@Orders", CALCULATE(DISTINCTCOUNT({order}){"".join(", " + t for t in tr)}))']
    body = f'GROUPBY(\n    ADDCOLUMNS(PerCustomer, "Orders per Customer", MIN([@Orders], {cap})),\n    [Orders per Customer],\n    "Customers", SUMX(CURRENTGROUP(), 1)\n)'
    dax = ctx.query(body, "[Orders per Customer]", variables)
    s = scope(filters)
    cols = ["Orders per Customer", "Customers"]
    return record("summary", "orders_per_customer", ctx,
                  [f"How many customers placed 1, 2, 3 and so on up to {cap} or more orders{s}?",
                   f"Show the distribution of customers by number of orders (grouping {cap} and above){s}.",
                   f"Count customers by how many orders they have placed, with {cap}+ as the last group{s}."],
                  [f"Group orders per customer: 1 to {cap - 1}, then {cap} or more", exclude_text(ctx)] + say_filters(filters), cols, "by orders per customer", dax, cols,
                  [[k, hist[k]] for k in sorted(hist)], ("opc", cap, sorted(filters)))


def order_size_bands(t1, t2, filters=(), names=None):
    """17b (held out): orders and sales by order size band (total sales of the order)."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    order, sa = ctx.c("Sales Order", "Sales Order"), ctx.c("Sales", "Sales Amount")
    totals = collections.defaultdict(float)
    for r in rows:
        totals[r["order"]] += r["sales"]
    names_ = [f"Under {t1}", f"{t1} to {t2}", f"{t2} or more"]
    band = lambda v: names_[0] if v < t1 else names_[1] if v < t2 else names_[2]
    agg = collections.defaultdict(lambda: [0, 0.0])
    for v in totals.values():
        a = agg[band(v)]; a[0] += 1; a[1] += v
    if len(agg) < 2:
        return None
    tr = ctx.treatas(filters)
    cal = lambda e: f"CALCULATE({', '.join([e] + tr)})"
    variables = [f'PerOrder = ADDCOLUMNS(CALCULATETABLE(VALUES({order}){"".join(", " + t for t in tr)}), "@Total", {cal(f"SUM({sa})")})',
                 f'Banded = ADDCOLUMNS(PerOrder, "Order Size Band", SWITCH(TRUE(), [@Total] < {t1}, "{names_[0]}", [@Total] < {t2}, "{names_[1]}", "{names_[2]}"))']
    dax = ctx.query('GROUPBY(\n    Banded,\n    [Order Size Band],\n    "Orders", SUMX(CURRENTGROUP(), 1),\n    "Total Sales", SUMX(CURRENTGROUP(), [@Total])\n)', "[Orders] DESC", variables)
    s = scope(filters)
    cols = ["Order Size Band", "Orders", "Total Sales"]
    return record("summary", "order_size_bands", ctx,
                  [f"How many orders fall under {t1}, between {t1} and {t2}, and {t2} or more{s}, and how much do they sell?",
                   f"Group orders by their total value into three bands ({t1} and {t2} as the limits){s}.",
                   f"Show orders and sales by order size: under {t1}, {t1} to {t2}, {t2}+{s}."],
                  [f"Order size = total sales of the order", f"Bands: under {t1}; {t1} to under {t2}; {t2} or more"] + say_filters(filters), cols, "Orders descending", dax, cols,
                  [[k, v[0], v[1]] for k, v in sorted(agg.items(), key=lambda x: -x[1][0])], ("osb", t1, t2, sorted(filters)))


def price_bands(t1, t2, filters=(), names=None):
    """17c: units and sales by the product list price band."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    lp, sa, qt = ctx.c("Product", "List Price"), ctx.c("Sales", "Sales Amount"), ctx.c("Sales", "Order Quantity")
    names_ = [f"Under {t1}", f"{t1} to {t2}", f"{t2} or more"]
    band = lambda v: names_[0] if v < t1 else names_[1] if v < t2 else names_[2]
    agg = collections.defaultdict(lambda: [0, 0.0])
    for r in rows:
        a = agg[band(r["list_price"])]; a[0] += r["qty"]; a[1] += r["sales"]
    if len(agg) < 2:
        return None
    tr = ctx.treatas(filters)
    cal = lambda e: f"CALCULATE({', '.join([e] + tr)})" if tr else f"CALCULATE({e})"
    variables = [f'PerPrice = ADDCOLUMNS(VALUES({lp}), "@Units", {cal(f"SUM({qt})")}, "@Sales", {cal(f"SUM({sa})")}, '
                 f'"List Price Band", SWITCH(TRUE(), {lp} < {t1}, "{names_[0]}", {lp} < {t2}, "{names_[1]}", "{names_[2]}"))']
    dax = ctx.query('FILTER(\n    GROUPBY(\n        PerPrice,\n        [List Price Band],\n        "Units Sold", SUMX(CURRENTGROUP(), [@Units]),\n        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])\n    ),\n    [Units Sold] > 0\n)', "[Total Sales] DESC", variables)
    s = scope(filters)
    cols = ["List Price Band", "Units Sold", "Total Sales"]
    return record("summary", "price_bands", ctx,
                  [f"How many units and how much sales come from products priced under {t1}, {t1} to {t2}, and {t2} or more{s}?",
                   f"Break down units and sales by list price band ({t1} and {t2} as the limits){s}.",
                   f"Show sales by product price band: under {t1}, between {t1} and {t2}, and {t2}+{s}."],
                  [f"Price band by list price: under {t1}; {t1} to under {t2}; {t2} or more"] + say_filters(filters), cols, "Total Sales descending", dax, cols,
                  [[k, v[0], v[1]] for k, v in sorted(agg.items(), key=lambda x: -x[1][1])], ("pb", t1, t2, sorted(filters)))


def by_weekday(filters=(), names=None):
    """17d: orders and sales by day of the week (1 = Monday)."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    dt, order = ctx.c("Date", "Date"), ctx.c("Sales Order", "Sales Order")
    sales_ref, orders_ref = ctx.m("sales"), ctx.m("orders")
    agg = collections.defaultdict(lambda: [set(), 0.0])
    for r in rows:
        a = agg[r["date"].isoweekday()]; a[0].add(r["order"]); a[1] += r["sales"]
    if len(agg) < 7:
        return None
    tr = ctx.treatas(filters)
    cal = lambda e: f"CALCULATE({', '.join([e] + tr)})" if tr else e
    variables = [f'PerDay = ADDCOLUMNS(VALUES({dt}), "@Sales", {cal(sales_ref)}, "@Orders", {cal(orders_ref)}, "Weekday Number", WEEKDAY({dt}, 2))']
    dax = ctx.query('FILTER(\n    GROUPBY(\n        PerDay,\n        [Weekday Number],\n        "Orders", SUMX(CURRENTGROUP(), [@Orders]),\n        "Total Sales", SUMX(CURRENTGROUP(), [@Sales])\n    ),\n    NOT ISBLANK([Weekday Number])\n)', "[Weekday Number]", variables)
    s = scope(filters)
    cols = ["Weekday Number", "Orders", "Total Sales"]
    return record("summary", "by_weekday", ctx,
                  [f"How many orders and how much sales do we get on each day of the week{s}?",
                   f"Show orders and sales by weekday{s} (Monday is 1).",
                   f"Which weekdays are busiest{s}? Give orders and sales per day of the week."],
                  ["Weekday Number: 1 = Monday to 7 = Sunday"] + say_filters(filters), cols, "by weekday", dax, cols,
                  [[k, len(v[0]), v[1]] for k, v in sorted(agg.items())], ("wd", sorted(filters)))


# ---------------------------------------------------------------- 6 run rate
def run_rate_top(dim, n, end, days, filters=(), names=None):
    """6a: top n of a dimension by daily sales run rate over the last `days` days up to `end`."""
    ctx = Ctx(names)
    start = end - D.timedelta(days - 1)
    rows = rows_between(where(ROWS, filters), start, end)
    totals = collections.defaultdict(float)
    for r in rows:
        totals[r[dim]] += r["sales"]
    ranked = sorted(totals.items(), key=lambda x: -x[1])
    if len(ranked) < n or (len(ranked) > n and abs(ranked[n - 1][1] - ranked[n][1]) < 1e-6):
        return None
    col, sa, dt = ctx.d(dim), ctx.c("Sales", "Sales Amount"), ctx.c("Date", "Date")
    args = [col] + ctx.treatas(filters) + [f"DATESBETWEEN({dt}, {dax_date(start)}, {dax_date(end)})", f'"Daily Run Rate", DIVIDE(SUM({sa}), {days})']
    dax = ctx.query(f"TOPN(\n    {n},\n    {block('SUMMARIZECOLUMNS', args).replace(chr(10), chr(10) + '    ')},\n    [Daily Run Rate], DESC\n)", "[Daily Run Rate] DESC")
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Daily Run Rate"]
    return record("summary", "run_rate_top", ctx,
                  [f"Rank {B_label(dim)} by daily sales run rate (total sales divided by {days} days) {say_window(start, end)}{s} and keep the top {n}.",
                   f"What are the top {n} {B_label(dim)} values by sales per day over the {days} days up to {end.isoformat()}{s}?",
                   f"Which {n} {B_label(dim)} entries have the highest daily run rate in the last {days} days of {end.isoformat()}{s}?"],
                  [f"Date from {start.isoformat()} to {end.isoformat()}", f"Daily Run Rate = total sales divided by {days}", f"Top {n}"] + say_filters(filters), cols,
                  "Daily Run Rate descending", dax, cols, [[k, v / days] for k, v in ranked[:n]], ("rrt", dim, n, end, days, sorted(filters)))


def projected_year(fy, asof, filters=(), names=None):
    """6b: if the fiscal year keeps its pace so far, what will its sales reach?"""
    ctx = Ctx(names)
    y = int(fy[2:])
    start, end = D.date(y - 1, 7, 1), D.date(y, 6, 30)
    if not start < asof < end:
        return None
    rows = rows_between(where(ROWS, filters), start, asof)
    total = sum(r["sales"] for r in rows)
    elapsed, length = (asof - start).days + 1, (end - start).days + 1
    if not total:
        return None
    dt, sa = ctx.c("Date", "Date"), ctx.c("Sales", "Sales Amount")
    tr = "".join(", " + t for t in ctx.treatas(filters))
    variables = [f"ToDate = CALCULATE(SUM({sa}), DATESBETWEEN({dt}, {dax_date(start)}, {dax_date(asof)}){tr})",
                 f"DaysElapsed = DATEDIFF({dax_date(start)}, {dax_date(asof)}, DAY) + 1", f"DaysInYear = DATEDIFF({dax_date(start)}, {dax_date(end)}, DAY) + 1"]
    dax = ctx.query('ROW(\n    "Sales to Date", ToDate,\n    "Days Elapsed", DaysElapsed,\n    "Projected Full Year", DIVIDE(ToDate, DaysElapsed) * DaysInYear\n)', None, variables)
    s = scope(filters)
    cols = ["Sales to Date", "Days Elapsed", "Projected Full Year"]
    return record("summary", "projected_year", ctx,
                  [f"If {fy} keeps selling at its pace up to {asof.isoformat()}{s}, what will full-year sales reach?",
                   f"Project {fy} sales for the whole fiscal year{s} from the daily rate up to {asof.isoformat()}.",
                   f"Using sales per day from the start of {fy} to {asof.isoformat()}{s}, what is the projected full year?"],
                  [f"Fiscal year {fy} runs {start.isoformat()} to {end.isoformat()}", f"Sales to date from {start.isoformat()} to {asof.isoformat()}",
                   "Projected Full Year = sales to date divided by days elapsed, times days in the fiscal year"] + say_filters(filters), cols, None, dax, cols,
                  [[total, elapsed, total / elapsed * length]], ("proj", fy, asof, sorted(filters)))


def run_rate_compare(dim, end, days, filters=(), names=None):
    """6d: daily run rate of the latest `days` days against the `days` before, per dimension."""
    ctx = Ctx(names)
    r_start, p_end = end - D.timedelta(days - 1), end - D.timedelta(days)
    p_start = p_end - D.timedelta(days - 1)
    base = where(ROWS, filters)
    rec, pri = collections.defaultdict(float), collections.defaultdict(float)
    for r in rows_between(base, r_start, end):
        rec[r[dim]] += r["sales"]
    for r in rows_between(base, p_start, p_end):
        pri[r[dim]] += r["sales"]
    keys = sorted(set(rec) | set(pri), key=str)
    if not keys or len(keys) > 40 or any(not pri[k] or not rec[k] for k in keys):
        return None
    col, sa, dt = ctx.d(dim), ctx.c("Sales", "Sales Amount"), ctx.c("Date", "Date")
    tr = "".join(", " + t for t in ctx.treatas(filters))
    win = lambda a, b: f"DATESBETWEEN({dt}, {dax_date(a)}, {dax_date(b)})"
    args = [col] + ctx.treatas(filters) + [f'"Recent Daily Rate", DIVIDE(CALCULATE(SUM({sa}), {win(r_start, end)}), {days})',
                                           f'"Prior Daily Rate", DIVIDE(CALCULATE(SUM({sa}), {win(p_start, p_end)}), {days})',
                                           f'"Change %", DIVIDE(CALCULATE(SUM({sa}), {win(r_start, end)}) - CALCULATE(SUM({sa}), {win(p_start, p_end)}), CALCULATE(SUM({sa}), {win(p_start, p_end)}))']
    dax = ctx.query(block("SUMMARIZECOLUMNS", args), col)
    label, s = ctx.label(dim), scope(filters)
    cols = [label, "Recent Daily Rate", "Prior Daily Rate", "Change %"]
    return record("summary", "run_rate_compare", ctx,
                  [f"For each {B_label(dim)}, compare the daily sales rate of the last {days} days up to {end.isoformat()} with the {days} days before{s}.",
                   f"Show the recent and prior daily run rate and the change per {B_label(dim)}{s} (recent = {days} days to {end.isoformat()}).",
                   f"Is each {B_label(dim)} selling faster or slower per day than in the previous {days} days{s}? Window ends {end.isoformat()}."],
                  [f"Recent window: {r_start.isoformat()} to {end.isoformat()}", f"Prior window: {p_start.isoformat()} to {p_end.isoformat()}",
                   f"Daily Run Rate = total sales divided by {days}"] + say_filters(filters), cols, f"by {label}", dax, cols,
                  [[k, rec[k] / days, pri[k] / days, (rec[k] - pri[k]) / pri[k]] for k in keys], ("rrc", dim, end, days, sorted(filters)))


def below_prior_rate(end, days, filters=(), names=None):
    """6c (held out): how many products sell less per day than in the window before."""
    ctx = Ctx(names)
    r_start, p_end = end - D.timedelta(days - 1), end - D.timedelta(days)
    p_start = p_end - D.timedelta(days - 1)
    base = where(ROWS, filters)
    rec, pri = collections.defaultdict(float), collections.defaultdict(float)
    for r in rows_between(base, r_start, end):
        rec[r["product"]] += r["sales"]
    for r in rows_between(base, p_start, p_end):
        pri[r["product"]] += r["sales"]
    both = [k for k in rec if k in pri]
    below = sum(1 for k in both if rec[k] < pri[k])
    if not both or not below or any(abs(rec[k] - pri[k]) < 1e-6 for k in both):
        return None
    pcol, sa, dt = ctx.d("product"), ctx.c("Sales", "Sales Amount"), ctx.c("Date", "Date")
    tr = ctx.treatas(filters)
    win = lambda a, b: f"CALCULATE(SUM({sa}), {', '.join([f'DATESBETWEEN({dt}, {dax_date(a)}, {dax_date(b)})'] + tr)})"
    variables = [f'PerProduct = ADDCOLUMNS(VALUES({pcol}), "@Recent", {win(r_start, end)}, "@Prior", {win(p_start, p_end)})',
                 "Compared = FILTER(PerProduct, NOT ISBLANK([@Recent]) && NOT ISBLANK([@Prior]))"]
    dax = ctx.query('ROW(\n    "Products Compared", COUNTROWS(Compared),\n    "Products Below Prior Rate", COUNTROWS(FILTER(Compared, [@Recent] < [@Prior])) + 0,\n    "Share Below", DIVIDE(COUNTROWS(FILTER(Compared, [@Recent] < [@Prior])) + 0, COUNTROWS(Compared))\n)', None, variables)
    s = scope(filters)
    cols = ["Products Compared", "Products Below Prior Rate", "Share Below"]
    return record("summary", "below_prior_rate", ctx,
                  [f"How many products sell less per day in the last {days} days up to {end.isoformat()} than in the {days} days before{s}?",
                   f"Count products whose daily sales rate dropped against the previous {days} days (window ends {end.isoformat()}){s}, with the share.",
                   f"Which share of products slowed down in the {days} days to {end.isoformat()} compared with the {days} days earlier{s}?"],
                  [f"Recent window: {r_start.isoformat()} to {end.isoformat()}", f"Prior window: {p_start.isoformat()} to {p_end.isoformat()}",
                   "Compared = products with sales in both windows", "Below = recent sales lower than prior sales"] + say_filters(filters), cols, None, dax, cols,
                  [[len(both), below, below / len(both)]], ("below", end, days, sorted(filters)))


BUILDERS = ("ship_days", "unshipped_orders", "order_gaps", "longest_gaps", "orders_per_customer", "order_size_bands", "price_bands", "by_weekday",
            "run_rate_top", "projected_year", "run_rate_compare", "below_prior_rate")
for _n in BUILDERS:
    globals()[_n] = traced(globals()[_n])
