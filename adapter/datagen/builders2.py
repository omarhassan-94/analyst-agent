"""New question families (see docs/question_shapes.md). Same contract as builders.py: each builder returns one record with the
structured request, the DAX and an independently computed (Python) answer. Builders take `names` so renamed schemas can be replayed.

Batch 1: 11 active-customer retention, 12 lapsed and win-back, 13 set logic.
Periods are ("fy", "FY2019") or ("cal", first_date, last_date).
"""
import calendar, collections, datetime as D, functools
import builders as B
from builders import Ctx, record, block, say_filters, scope, dax_date
from reference import ROWS, group, where, shift

CUST = [r for r in ROWS if r["customer"] != -1]  # customers exist only for internet orders
CUST_ONLY = tuple(CUST)


# ---------------------------------------------------------------- helpers
def rows_for(filters):
    return where(CUST, list(filters)) if filters else CUST


def in_period(r, p):
    return r["fy"] == p[1] if p[0] == "fy" else p[1] <= r["date"] <= p[2]


def customers_in(rows, p):
    return {r["customer"] for r in rows if in_period(r, p)}


def period_filter_text(p):
    return f"Fiscal year = {p[1]}" if p[0] == "fy" else f"Date from {p[1].isoformat()} to {p[2].isoformat()}"


def period_words(p):
    if p[0] == "fy":
        return f"in {p[1]}"
    if p[1] == D.date(p[1].year, 1, 1) and p[2] == D.date(p[1].year, 12, 31):
        return f"in {p[1].year}"
    return f"between {p[1].isoformat()} and {p[2].isoformat()}"


def period_conds(ctx, p):
    if p[0] == "fy":
        return [f'{ctx.c("Date", "Fiscal Year")} = "{p[1]}"']
    d = ctx.c("Date", "Date")
    return [f"{d} >= {dax_date(p[1])}", f"{d} <= {dax_date(p[2])}"]


def cust_set(ctx, conds, filters):
    ck = ctx.c("Sales", "CustomerKey")
    return f"CALCULATETABLE(VALUES({ck}), {', '.join([f'{ck} <> -1'] + list(conds) + ctx.treatas(filters))})"


def month_range(start, end):
    out, m = [], start
    while m <= end:
        out.append(m)
        m = shift(m, 1)
    return out


def month_first_last(m):
    y, mo = divmod(m, 100)
    return D.date(y, mo, 1), D.date(y, mo, calendar.monthrange(y, mo)[1])


def exclude_text(ctx):
    return f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1"


def safe_div(a, b):
    return a / b if b else None


# ---------------------------------------------------------------- 11 active-customer retention
def _retention_rows(rows, months):
    active = collections.defaultdict(set)
    for r in rows:
        active[r["month"]].add(r["customer"])
    return {m: (len(active[m]), len(active[m] & active[shift(m, 1)])) for m in months}


def retention_monthly(start, end, filters=(), names=None):
    """11a: per month, customers who ordered and how many of them ordered again the following month."""
    ctx, rows = Ctx(names), rows_for(filters)
    mk = ctx.c("Date", "MonthKey")
    stats = _retention_rows(rows, month_range(start, end))
    if any(a == 0 for a, _ in stats.values()):
        return None
    tr = ctx.treatas(filters)
    this = cust_set(ctx, [], filters)
    later = f"CALCULATETABLE(VALUES({ctx.c('Sales', 'CustomerKey')}), REMOVEFILTERS({ctx.t('Date')}), {mk} = IF(MOD(m, 100) = 12, m + 89, m + 1), {ctx.c('Sales', 'CustomerKey')} <> -1" + "".join(", " + t for t in tr) + ")"
    body = (f"GENERATE(\n    FILTER(VALUES({mk}), {mk} >= {start} && {mk} <= {end}),\n    VAR m = {mk}\n    VAR ThisMonth = {this}\n    VAR LaterMonth = {later}\n"
            f'    RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, '
            f'"Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))\n)')
    dax = ctx.query(body, mk)
    out = [[m, a, k, k / a] for m, (a, k) in sorted(stats.items())]
    s = scope(filters)
    return record("summary", "retention_monthly", ctx,
                  [f"For each month from {start} to {end}, how many customers ordered and how many of them ordered again the next month{s}?",
                   f"Show month-to-month customer retention from {start} to {end}{s}.",
                   f"Per month ({start} to {end}), what share of buying customers came back the following month{s}?"],
                  [f"Month from {start} to {end}", exclude_text(ctx), "Active = at least one order in that month",
                   "Retained = active in the month and in the following month"] + say_filters(filters),
                  ["MonthKey", "Active Customers", "Retained Customers", "Retention Rate"], "by month", dax,
                  ["MonthKey", "Active Customers", "Retained Customers", "Retention Rate"], out, ("ret_m", start, end, sorted(filters)))


def retention_by_country(start, end, names=None):
    """11b: the same by customer country."""
    ctx = Ctx(names)
    mk, cc = ctx.c("Date", "MonthKey"), ctx.c("Customer", "Country-Region")
    months = month_range(start, end)
    out = []
    for c, rs in sorted(group(CUST, "customer_country").items()):
        for m, (a, k) in sorted(_retention_rows(rs, months).items()):
            if a:
                out.append([c[0], m, a, k, k / a])
    if not out or len(out) > 60:
        return None
    this, ck = cust_set(ctx, [], ()), ctx.c("Sales", "CustomerKey")
    later = f"CALCULATETABLE(VALUES({ck}), REMOVEFILTERS({ctx.t('Date')}), {mk} = IF(MOD(m, 100) = 12, m + 89, m + 1), {ck} <> -1)"
    body = (f"FILTER(\n    GENERATE(\n        CROSSJOIN(VALUES({cc}), FILTER(VALUES({mk}), {mk} >= {start} && {mk} <= {end})),\n        VAR m = {mk}\n        VAR ThisMonth = {this}\n        VAR LaterMonth = {later}\n"
            f'        RETURN ROW("Active Customers", COUNTROWS(ThisMonth) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, '
            f'"Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisMonth, LaterMonth)) + 0, COUNTROWS(ThisMonth)))\n    ),\n    [Active Customers] > 0\n)')
    dax = ctx.query(body, f"{cc}, {mk}")
    label = ctx.label("customer_country")
    return record("summary", "retention_by_country", ctx,
                  [f"For each customer country and month from {start} to {end}, how many customers ordered and how many ordered again the next month?",
                   f"Show month-to-month retention by customer country, {start} to {end}.",
                   f"Which countries keep their buying customers from one month to the next ({start} to {end})?"],
                  [f"Month from {start} to {end}", exclude_text(ctx), "Active = at least one order in that month",
                   "Retained = active in the month and in the following month"],
                  [label, "MonthKey", "Active Customers", "Retained Customers", "Retention Rate"], f"by {label}, then month", dax,
                  [label, "MonthKey", "Active Customers", "Retained Customers", "Retention Rate"], out, ("ret_c", start, end))


def retention_between(base, later, filters=(), by_country=False, names=None):
    """11c: of the customers who bought in one period, how many bought again in a later period."""
    ctx, rows = Ctx(names), rows_for(filters)
    a_set, b_set = customers_in(rows, base), customers_in(rows, later)
    if not a_set or not (a_set & b_set):
        return None
    base_t, later_t = cust_set(ctx, period_conds(ctx, base), filters), cust_set(ctx, period_conds(ctx, later), filters)
    outputs = ["Base Customers", "Returning Customers", "Retention Rate"]
    cols = '"Base Customers", COUNTROWS(BasePeriod) + 0, "Returning Customers", COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, "Retention Rate", DIVIDE(COUNTROWS(INTERSECT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod))'
    if not by_country:
        dax = ctx.query(f"ROW(\n    {cols}\n)", None, [f"BasePeriod = {base_t}", f"LaterPeriod = {later_t}"])
        out = [[len(a_set), len(a_set & b_set), len(a_set & b_set) / len(a_set)]]
        sort, label = None, None
    else:
        cc = ctx.c("Customer", "Country-Region")
        out = []
        for (c,), rs in sorted(group(rows, "customer_country").items()):
            a, b = customers_in(rs, base), customers_in(rs, later)
            if a:
                out.append([c, len(a), len(a & b), len(a & b) / len(a)])
        body = f"FILTER(\n    GENERATE(\n        VALUES({cc}),\n        VAR BasePeriod = {base_t}\n        VAR LaterPeriod = {later_t}\n        RETURN ROW({cols})\n    ),\n    [Base Customers] > 0\n)"
        dax = ctx.query(body, cc)
        label = ctx.label("customer_country")
        outputs, sort = [label] + outputs, f"by {label}"
    s = scope(filters)
    return record("summary", "retention_between", ctx,
                  [f"Of the customers who bought {period_words(base)}, how many bought again {period_words(later)}{s}" + (", by customer country?" if by_country else ", and what share is that?"),
                   f"What is the customer retention from {period_words(base)} to {period_words(later)}{s}" + (" for each customer country?" if by_country else "?"),
                   f"Count the customers active {period_words(base)} who also ordered {period_words(later)}{s}, with the retention rate" + (" per customer country." if by_country else ".")],
                  ["Base period: " + period_filter_text(base), "Later period: " + period_filter_text(later), exclude_text(ctx),
                   "Returning = ordered in both periods"] + say_filters(filters), outputs, sort, dax, outputs, out,
                  ("ret_b", base, later, sorted(filters), by_country))


# ---------------------------------------------------------------- 12 lapsed and win-back
def lapsed_customers(base, later, n=None, filters=(), names=None):
    """12a: customers who bought in the base period but not in the later one (count and share, or the top n by base spend)."""
    ctx, rows = Ctx(names), rows_for(filters)
    a_set, b_set = customers_in(rows, base), customers_in(rows, later)
    lost = a_set - b_set
    if not lost:
        return None
    base_t, later_t = cust_set(ctx, period_conds(ctx, base), filters), cust_set(ctx, period_conds(ctx, later), filters)
    variables = [f"BasePeriod = {base_t}", f"LaterPeriod = {later_t}", "Lapsed = EXCEPT(BasePeriod, LaterPeriod)"]
    s = scope(filters)
    common = ["Base period: " + period_filter_text(base), "Later period: " + period_filter_text(later), exclude_text(ctx),
              "Lapsed = ordered in the base period but not in the later period"] + say_filters(filters)
    if n is None:
        dax = ctx.query('ROW(\n    "Lapsed Customers", COUNTROWS(Lapsed) + 0,\n    "Share of Base Customers", DIVIDE(COUNTROWS(Lapsed), COUNTROWS(BasePeriod))\n)', None, variables)
        return record("summary", "lapsed_count", ctx,
                      [f"How many customers who bought {period_words(base)} did not buy {period_words(later)}{s}, and what share of them is that?",
                       f"Count the customers lost between {period_words(base)} and {period_words(later)}{s} and show the share of the base.",
                       f"Which share of the {period_words(base)} buyers never came back {period_words(later)}{s}? Give the count too."],
                      common, ["Lapsed Customers", "Share of Base Customers"], None, dax, ["Lapsed Customers", "Share of Base Customers"],
                      [[len(lost), len(lost) / len(a_set)]], ("lapsed_n", base, later, sorted(filters)))
    spend = collections.defaultdict(float)
    for r in rows:
        if r["customer"] in lost and in_period(r, base):
            spend[r["customer"]] += r["sales"]
    ranked = sorted(spend.items(), key=lambda x: -x[1])
    if len(ranked) < n or (len(ranked) > n and abs(ranked[n - 1][1] - ranked[n][1]) < 1e-6):
        return None
    ck, sa = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "Sales Amount")
    inner = f'ADDCOLUMNS(Lapsed, "Sales in Base Period", CALCULATE(SUM({sa}), {", ".join(period_conds(ctx, base) + ctx.treatas(filters))}))'
    dax = ctx.query(f"TOPN(\n    {n},\n    {inner},\n    [Sales in Base Period], DESC\n)", "[Sales in Base Period] DESC", variables)
    label = ctx.col_name("Sales", "CustomerKey")
    return record("summary", "lapsed_top", ctx,
                  [f"Which {n} customers who bought {period_words(base)} but not {period_words(later)} spent the most{s}?",
                   f"List the top {n} lost customers (bought {period_words(base)}, nothing {period_words(later)}) by their spend{s}.",
                   f"Give me the {n} biggest customers we lost between {period_words(base)} and {period_words(later)}{s}."],
                  common + [f"Top {n}"], [label, "Sales in Base Period"], "Sales in Base Period descending", dax, [label, "Sales in Base Period"],
                  [[c, v] for c, v in ranked[:n]], ("lapsed_t", base, later, n, sorted(filters)))


def lapsed_recent(asof, days, filters=(), names=None):
    """12b: customers whose last order (up to `asof`) is older than `days` days."""
    ctx, rows = Ctx(names), [r for r in rows_for(filters) if r["date"] <= asof]
    cutoff = asof - D.timedelta(days)
    last = {}
    for r in rows:
        last[r["customer"]] = max(last.get(r["customer"], r["date"]), r["date"])
    lost = sum(1 for d in last.values() if d <= cutoff)
    if not last or not lost:
        return None
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    asof_key, cut_key = asof.year * 10000 + asof.month * 100 + asof.day, cutoff.year * 10000 + cutoff.month * 100 + cutoff.day
    tr = "".join(", " + t for t in ctx.treatas(filters))
    inner = ", ".join([f"VALUES({ck})", f"{ck} <> -1", f"{dk} <= {asof_key}"] + ctx.treatas(filters))
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE({inner}), "@LastOrder", CALCULATE(MAX({dk}), {dk} <= {asof_key}{tr}))']
    dax = ctx.query('ROW(\n    "Lapsed Customers", COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= %d)) + 0,\n    "Share of Customers", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@LastOrder] <= %d)), COUNTROWS(PerCustomer))\n)' % (cut_key, cut_key), None, variables)
    s = scope(filters)
    return record("summary", "lapsed_recent", ctx,
                  [f"As of {asof.isoformat()}, how many customers have not ordered in the last {days} days{s}, and what share of all customers is that?",
                   f"Count the customers with no order in the {days} days up to {asof.isoformat()}{s}, with their share.",
                   f"How many of our customers went quiet for {days} days as of {asof.isoformat()}{s}?"],
                  [f"As of {asof.isoformat()}", f"Lapsed = no order in the last {days} days", exclude_text(ctx)] + say_filters(filters),
                  ["Lapsed Customers", "Share of Customers"], None, dax, ["Lapsed Customers", "Share of Customers"],
                  [[lost, lost / len(last)]], ("lapsed_r", asof, days, sorted(filters)))


def lapsed_by_country(base, later, names=None):
    """12c: the share of the base period's customers lost, per customer country."""
    ctx = Ctx(names)
    out = []
    for (c,), rs in sorted(group(CUST, "customer_country").items()):
        a, b = customers_in(rs, base), customers_in(rs, later)
        if a:
            out.append([c, len(a), len(a - b), len(a - b) / len(a)])
    if len(out) < 2:
        return None
    cc = ctx.c("Customer", "Country-Region")
    base_t, later_t = cust_set(ctx, period_conds(ctx, base), ()), cust_set(ctx, period_conds(ctx, later), ())
    body = (f"FILTER(\n    GENERATE(\n        VALUES({cc}),\n        VAR BasePeriod = {base_t}\n        VAR LaterPeriod = {later_t}\n"
            f'        RETURN ROW("Base Customers", COUNTROWS(BasePeriod) + 0, "Lapsed Customers", COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, '
            f'"Lost Share", DIVIDE(COUNTROWS(EXCEPT(BasePeriod, LaterPeriod)) + 0, COUNTROWS(BasePeriod)))\n    ),\n    [Base Customers] > 0\n)')
    dax = ctx.query(body, cc)
    label, outs = ctx.label("customer_country"), None
    outs = [label, "Base Customers", "Lapsed Customers", "Lost Share"]
    return record("summary", "lapsed_by_country", ctx,
                  [f"For each customer country, what share of the customers who bought {period_words(base)} did not buy {period_words(later)}?",
                   f"Show lost customers by customer country: bought {period_words(base)}, absent {period_words(later)}.",
                   f"Which countries lost the largest share of their {period_words(base)} buyers by {period_words(later)}?"],
                  ["Base period: " + period_filter_text(base), "Later period: " + period_filter_text(later), exclude_text(ctx),
                   "Lapsed = ordered in the base period but not in the later period"], outs, f"by {label}", dax, outs, out, ("lapsed_c", base, later))


# ---------------------------------------------------------------- 13 set logic
def bought_in_both(p1, p2, n=None, filters=(), names=None):
    """13a: customers who bought in both periods (count, or top n by their spend over both)."""
    ctx, rows = Ctx(names), rows_for(filters)
    both = customers_in(rows, p1) & customers_in(rows, p2)
    if not both:
        return None
    t1, t2 = cust_set(ctx, period_conds(ctx, p1), filters), cust_set(ctx, period_conds(ctx, p2), filters)
    variables = [f"FirstPeriod = {t1}", f"SecondPeriod = {t2}", "InBoth = INTERSECT(FirstPeriod, SecondPeriod)"]
    s = scope(filters)
    common = ["First period: " + period_filter_text(p1), "Second period: " + period_filter_text(p2), exclude_text(ctx), "In both = ordered in both periods"] + say_filters(filters)
    if n is None:
        dax = ctx.query('ROW(\n    "Customers in Both Periods", COUNTROWS(InBoth) + 0\n)', None, variables)
        return record("summary", "both_count", ctx,
                      [f"How many customers bought both {period_words(p1)} and {period_words(p2)}{s}?",
                       f"Count the customers who ordered {period_words(p1)} as well as {period_words(p2)}{s}.",
                       f"Number of customers present in both {period_words(p1)} and {period_words(p2)}{s}?"],
                      common, ["Customers in Both Periods"], None, dax, ["Customers in Both Periods"], [[len(both)]], ("both_n", p1, p2, sorted(filters)))
    spend = collections.defaultdict(float)
    for r in rows:
        if r["customer"] in both and (in_period(r, p1) or in_period(r, p2)):
            spend[r["customer"]] += r["sales"]
    ranked = sorted(spend.items(), key=lambda x: -x[1])
    if len(ranked) < n or (len(ranked) > n and abs(ranked[n - 1][1] - ranked[n][1]) < 1e-6):
        return None
    sa, tr = ctx.c("Sales", "Sales Amount"), ctx.treatas(filters)
    total = f'CALCULATE(SUM({sa}), {", ".join(period_conds(ctx, p1) + tr)}) + CALCULATE(SUM({sa}), {", ".join(period_conds(ctx, p2) + tr)})'
    dax = ctx.query(f'TOPN(\n    {n},\n    ADDCOLUMNS(InBoth, "Total Sales", {total}),\n    [Total Sales], DESC\n)', "[Total Sales] DESC", variables)
    label = ctx.col_name("Sales", "CustomerKey")
    return record("summary", "both_top", ctx,
                  [f"Which {n} customers who bought both {period_words(p1)} and {period_words(p2)} spent the most across the two periods{s}?",
                   f"List the top {n} customers active {period_words(p1)} and {period_words(p2)} by their combined sales{s}.",
                   f"Top {n} customers present in both {period_words(p1)} and {period_words(p2)}, ranked by total spend{s}?"],
                  common + [f"Top {n}"], [label, "Total Sales"], "Total Sales descending", dax, [label, "Total Sales"],
                  [[c, v] for c, v in ranked[:n]], ("both_t", p1, p2, n, sorted(filters)))


def bought_both_categories(first, second, period=None, names=None):
    """13b: customers who bought from two product categories."""
    ctx = Ctx(names)
    rows = [r for r in CUST if period is None or in_period(r, period)]
    a = {r["customer"] for r in rows if r["category"] == first}
    b = {r["customer"] for r in rows if r["category"] == second}
    if not a or not (a & b):
        return None
    cat = ctx.c("Product", "Category")
    conds = period_conds(ctx, period) if period else []
    ta = cust_set(ctx, conds, [("category", first)])
    tb = cust_set(ctx, conds, [("category", second)])
    outs = [f"{first} Buyers", f"Also Bought {second}", "Share"]
    dax = ctx.query(f'ROW(\n    "{outs[0]}", COUNTROWS(FirstBuyers) + 0,\n    "{outs[1]}", COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)) + 0,\n    "Share", DIVIDE(COUNTROWS(INTERSECT(FirstBuyers, SecondBuyers)), COUNTROWS(FirstBuyers))\n)', None,
                    [f"FirstBuyers = {ta}", f"SecondBuyers = {tb}"])
    when = f" {period_words(period)}" if period else ""
    return record("summary", "both_categories", ctx,
                  [f"How many customers bought {first}{when}, and how many of them also bought {second}?",
                   f"Of the {first} buyers{when}, how many also purchased {second}, and what share is that?",
                   f"Count customers who bought both {first} and {second}{when}, relative to all {first} buyers."],
                  [f"Product category = {first}", f"Also product category = {second}", exclude_text(ctx)] + ([period_filter_text(period)] if period else []),
                  outs, None, dax, outs, [[len(a), len(a & b), len(a & b) / len(a)]], ("both_c", first, second, period))


def bought_only_category(category, period=None, names=None):
    """13c: customers who bought only from one product category."""
    ctx = Ctx(names)
    rows = [r for r in CUST if period is None or in_period(r, period)]
    a = {r["customer"] for r in rows if r["category"] == category}
    others = {r["customer"] for r in rows if r["category"] != category}
    only = a - others
    if not only or not a:
        return None
    cat = ctx.c("Product", "Category")
    conds = period_conds(ctx, period) if period else []
    ta = cust_set(ctx, conds, [("category", category)])
    tb = cust_set(ctx, conds + [f'{cat} <> "{category}"'], [])
    outs = [f"{category} Buyers", f"Only {category}", "Share"]
    dax = ctx.query(f'ROW(\n    "{outs[0]}", COUNTROWS(CategoryBuyers) + 0,\n    "{outs[1]}", COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)) + 0,\n    "Share", DIVIDE(COUNTROWS(EXCEPT(CategoryBuyers, OtherBuyers)), COUNTROWS(CategoryBuyers))\n)', None,
                    [f"CategoryBuyers = {ta}", f"OtherBuyers = {tb}"])
    when = f" {period_words(period)}" if period else ""
    return record("summary", "only_category", ctx,
                  [f"How many customers bought {category}{when}, and how many of them bought nothing else?",
                   f"Of the {category} buyers{when}, which share only ever bought {category}? Give the counts too.",
                   f"Count customers whose purchases{when} were {category} only, next to all {category} buyers."],
                  [f"Product category = {category}", f"Only = no purchase outside {category}", exclude_text(ctx)] + ([period_filter_text(period)] if period else []),
                  outs, None, dax, outs, [[len(a), len(only), len(only) / len(a)]], ("only_c", category, period))


# ---------------------------------------------------------------- held-out shapes of this batch (test set only)
QUARTERS = [f"FY{y} Q{q}" for y in (2018, 2019, 2020) for q in (1, 2, 3, 4)]


def _next_quarter(q):
    return QUARTERS[QUARTERS.index(q) + 1]


def retention_quarterly(first_q, last_q, filters=(), names=None):
    """11d: per fiscal quarter, customers who ordered and how many ordered again the next quarter."""
    ctx, rows = Ctx(names), rows_for(filters)
    quarters = QUARTERS[QUARTERS.index(first_q):QUARTERS.index(last_q) + 1]
    active = collections.defaultdict(set)
    for r in rows:
        active[r["quarter"]].add(r["customer"])
    if any(not active[q] for q in quarters):
        return None
    qc, ck = ctx.c("Date", "Fiscal Quarter"), ctx.c("Sales", "CustomerKey")
    tr = "".join(", " + t for t in ctx.treatas(filters))
    this = cust_set(ctx, [], filters)
    later = f"CALCULATETABLE(VALUES({ck}), REMOVEFILTERS({ctx.t('Date')}), {qc} = nxt, {ck} <> -1{tr})"
    nxt = f'IF(RIGHT(q, 1) = "4", "FY" & (VALUE(MID(q, 3, 4)) + 1) & " Q1", LEFT(q, 8) & (VALUE(RIGHT(q, 1)) + 1))'
    body = (f'GENERATE(\n    FILTER(VALUES({qc}), {qc} >= "{first_q}" && {qc} <= "{last_q}"),\n    VAR q = {qc}\n    VAR nxt = {nxt}\n    VAR ThisQuarter = {this}\n    VAR LaterQuarter = {later}\n'
            f'    RETURN ROW("Active Customers", COUNTROWS(ThisQuarter) + 0, "Retained Customers", COUNTROWS(INTERSECT(ThisQuarter, LaterQuarter)) + 0, '
            f'"Retention Rate", DIVIDE(COUNTROWS(INTERSECT(ThisQuarter, LaterQuarter)) + 0, COUNTROWS(ThisQuarter)))\n)')
    dax = ctx.query(body, qc)
    out = []
    for q in quarters:
        a = active[q]; k = len(a & active[_next_quarter(q)]); out.append([q, len(a), k, k / len(a)])
    label, s = ctx.col_name("Date", "Fiscal Quarter"), scope(filters)
    cols = [label, "Active Customers", "Retained Customers", "Retention Rate"]
    return record("summary", "retention_quarterly", ctx,
                  [f"For each fiscal quarter from {first_q} to {last_q}, how many customers ordered and how many of them ordered again the next quarter{s}?",
                   f"Show quarter-to-quarter customer retention from {first_q} to {last_q}{s}.",
                   f"Per quarter ({first_q} to {last_q}), what share of buying customers came back the following quarter{s}?"],
                  [f"Fiscal quarter from {first_q} to {last_q}", exclude_text(ctx), "Active = at least one order in that quarter",
                   "Retained = active in the quarter and in the following quarter"] + say_filters(filters), cols, "by quarter", dax, cols, out,
                  ("ret_q", first_q, last_q, sorted(filters)))


def reactivated_customers(days, filters=(), names=None):
    """12d: customers who came back after a gap of at least `days` days between two consecutive order days."""
    ctx, rows = Ctx(names), rows_for(filters)
    dates = collections.defaultdict(set)
    for r in rows:
        dates[r["customer"]].add(r["date"])
    repeat = {c: sorted(d) for c, d in dates.items() if len(d) > 1}
    react = sum(1 for d in repeat.values() if max((b - a).days for a, b in zip(d, d[1:])) >= days)
    if not repeat or not react:
        return None
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    tr = "".join(", " + t for t in ctx.treatas(filters))
    to_date = lambda x: f"DATE(INT({x} / 10000), MOD(INT({x} / 100), 100), MOD({x}, 100))"
    gap = (f"MAXX(\n        OrderDays,\n        VAR d = {dk}\n        VAR prev = MAXX(FILTER(OrderDays, {dk} < d), {dk})\n"
           f"        RETURN IF(ISBLANK(prev), 0, DATEDIFF({to_date('prev')}, {to_date('d')}, DAY))\n    )")
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1{tr}), "@OrderDays", CALCULATE(DISTINCTCOUNT({dk}){tr}), '
                 f'"@MaxGap", VAR OrderDays = CALCULATETABLE(VALUES({dk}){(", " + ", ".join(ctx.treatas(filters))) if filters else ""}) RETURN {gap})']
    dax = ctx.query('ROW(\n    "Reactivated Customers", COUNTROWS(FILTER(PerCustomer, [@MaxGap] >= %d)) + 0,\n    "Share of Repeat Customers", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@MaxGap] >= %d)), COUNTROWS(FILTER(PerCustomer, [@OrderDays] > 1)))\n)' % (days, days), None, variables)
    s = scope(filters)
    return record("summary", "reactivated", ctx,
                  [f"How many customers came back after a gap of at least {days} days between two orders{s}, and what share of repeat customers is that?",
                   f"Count the customers who ordered again after {days} or more days away{s}, with their share of repeat buyers.",
                   f"Which share of repeat customers reactivated after a break of {days}+ days{s}? Give the count too."],
                  [f"Reactivated = two consecutive order days at least {days} days apart", "Repeat customer = ordered on more than one day", exclude_text(ctx)] + say_filters(filters),
                  ["Reactivated Customers", "Share of Repeat Customers"], None, dax, ["Reactivated Customers", "Share of Repeat Customers"],
                  [[react, react / len(repeat)]], ("react", days, sorted(filters)))


def bought_every_quarter(fy, at_least, filters=(), names=None):
    """13d: customers who ordered in at least `at_least` of the four quarters of a fiscal year (4 = every quarter)."""
    ctx, rows = Ctx(names), [r for r in rows_for(filters) if r["fy"] == fy]
    quarters = collections.defaultdict(set)
    for r in rows:
        quarters[r["customer"]].add(r["quarter"])
    hit = sum(1 for q in quarters.values() if len(q) >= at_least)
    if not quarters or not hit:
        return None
    ck, qc = ctx.c("Sales", "CustomerKey"), ctx.c("Date", "Fiscal Quarter")
    cond = period_conds(ctx, ("fy", fy))
    tr = ctx.treatas(filters)
    variables = [f'PerCustomer = ADDCOLUMNS({cust_set(ctx, cond, filters)}, "@Quarters", CALCULATE(COUNTROWS(SUMMARIZE({ctx.t("Sales")}, {qc})), {", ".join(cond + tr)}))']
    dax = ctx.query('ROW(\n    "Customers", COUNTROWS(FILTER(PerCustomer, [@Quarters] >= %d)) + 0,\n    "Share of Customers", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@Quarters] >= %d)), COUNTROWS(PerCustomer))\n)' % (at_least, at_least), None, variables)
    s = scope(filters)
    every = at_least == 4
    return record("summary", "every_quarter", ctx,
                  [(f"How many customers ordered in every quarter of {fy}{s}, and what share of that year's customers is that?" if every else f"How many customers ordered in at least {at_least} different quarters of {fy}{s}, and what share is that?"),
                   (f"Count the customers who bought in all four quarters of {fy}{s}, with their share." if every else f"Count customers active in {at_least} or more quarters of {fy}{s}, with their share of customers."),
                   (f"What share of {fy} customers{s} ordered in each of the four quarters? Give the count too." if every else f"Which share of {fy} customers{s} ordered in {at_least}+ quarters? Give the count too.")],
                  [period_filter_text(("fy", fy)), exclude_text(ctx), f"Active quarters = number of distinct fiscal quarters with an order", f"At least {at_least} active quarters"] + say_filters(filters),
                  ["Customers", "Share of Customers"], None, dax, ["Customers", "Share of Customers"], [[hit, hit / len(quarters)]], ("every_q", fy, at_least, sorted(filters)))


def _plain(x):
    if isinstance(x, D.date):
        return {"__date__": x.isoformat()}
    if isinstance(x, (tuple, list)):
        return [_plain(i) for i in x]
    return x


def _unplain(x):
    if isinstance(x, dict) and "__date__" in x:
        return D.date.fromisoformat(x["__date__"])
    if isinstance(x, list):
        return [_unplain(i) for i in x]
    return x


def traced(fn):
    @functools.wraps(fn)
    def wrap(*args, **kwargs):
        rec = fn(*args, **kwargs)
        if rec is not None and "names" not in kwargs:
            rec["call"] = {"fn": fn.__name__, "args": [_plain(a) for a in args], "kwargs": {k: _plain(v) for k, v in kwargs.items()}, "module": fn.__module__}
        return rec
    return wrap


BUILDERS = ("retention_monthly", "retention_by_country", "retention_between", "lapsed_customers", "lapsed_recent", "lapsed_by_country",
            "bought_in_both", "bought_both_categories", "bought_only_category",
            "retention_quarterly", "reactivated_customers", "bought_every_quarter")
for _n in BUILDERS:
    globals()[_n] = traced(globals()[_n])


def _as_period(x):
    """JSON turns tuples into lists; periods are tuples again here."""
    if isinstance(x, list) and x and x[0] in ("fy", "cal"):
        return (x[0],) + tuple(_unplain(i) for i in x[1:])
    return x


def replay(call, names=None):
    args = [_as_period(_unplain(a)) for a in call["args"]]
    kwargs = {k: _as_period(_unplain(v)) for k, v in call["kwargs"].items()}
    if "filters" in kwargs:
        kwargs["filters"] = [tuple(f) for f in kwargs["filters"]]
    return globals()[call["fn"]](*args, **kwargs, names=names or {})
