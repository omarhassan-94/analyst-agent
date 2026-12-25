"""Each builder turns parameters into one record: structured request, DAX, and an independently computed answer."""
import calendar, collections, datetime as D, functools
from reference import ROWS, PRODUCTS, value, group, where, between, shift, customer_orders, first_month, LAST_FULL_MONTH, DATA_END

DIMS = {"country": ("Sales Territory", "Country", "country"), "region": ("Sales Territory", "Region", "region"),
        "group": ("Sales Territory", "Group", "territory group"), "category": ("Product", "Category", "product category"),
        "subcategory": ("Product", "Subcategory", "subcategory"), "product": ("Product", "Product", "product"),
        "color": ("Product", "Color", "product color"), "business_type": ("Reseller", "Business Type", "reseller business type"),
        "reseller": ("Reseller", "Reseller", "reseller"), "channel": ("Sales Order", "Channel", "sales channel"),
        "customer_country": ("Customer", "Country-Region", "customer country"), "fy": ("Date", "Fiscal Year", "fiscal year")}

# measure key: (name, label, columns, expression)
MEASURES = {
    "sales": ("Total Sales", "sales", [("Sales", "Sales Amount")], "SUM({Sales.Sales Amount})"),
    "cost": ("Total Cost", "product cost", [("Sales", "Total Product Cost")], "SUM({Sales.Total Product Cost})"),
    "qty": ("Units Sold", "units sold", [("Sales", "Order Quantity")], "SUM({Sales.Order Quantity})"),
    "lines": ("Order Lines", "order lines", [], "COUNTROWS({Sales})"),
    "margin": ("Total Margin", "margin", [("Sales", "Sales Amount"), ("Sales", "Total Product Cost")],
               "SUM({Sales.Sales Amount}) - SUM({Sales.Total Product Cost})"),
    "margin_pct": ("Margin %", "margin percentage", [("Sales", "Sales Amount"), ("Sales", "Total Product Cost")],
                   "DIVIDE(SUM({Sales.Sales Amount}) - SUM({Sales.Total Product Cost}), SUM({Sales.Sales Amount}))"),
    "orders": ("Order Count", "number of orders", [("Sales Order", "Sales Order")], "DISTINCTCOUNT({Sales Order.Sales Order})"),
    "customers": ("Customer Count", "number of customers", [("Sales", "CustomerKey")],
                  "CALCULATE(DISTINCTCOUNT({Sales.CustomerKey}), KEEPFILTERS({Sales.CustomerKey} <> -1))"),
    "aov": ("Average Order Value", "average order value", [("Sales", "Sales Amount"), ("Sales Order", "Sales Order")],
            "DIVIDE(SUM({Sales.Sales Amount}), DISTINCTCOUNT({Sales Order.Sales Order}))"),
}


class Ctx:
    """Builds one query against a schema; `names` renames tables, columns and measures."""

    def __init__(self, names=None):
        self.names, self.tables, self.columns, self.measures = names or {}, [], [], []

    def t(self, table):
        name = self.names.get(table, table)
        if name not in self.tables:
            self.tables.append(name)
        return "'%s'" % name if " " in name or name in ("Date", "Product") else name

    def c(self, table, column):
        ref = "%s[%s]" % (self.t(table), self.names.get(f"{table}.{column}", column))
        plain = ref.replace("'", "")
        if plain not in self.columns:
            self.columns.append(plain)
        return ref

    def col_name(self, table, column):
        return self.names.get(f"{table}.{column}", column)

    def label(self, dim):
        return self.col_name(*DIMS[dim][:2])

    def d(self, dim):
        return self.c(*DIMS[dim][:2])

    def m(self, key):
        """Define (once) and reference a measure."""
        name, _, _, expression = MEASURES[key]
        name = self.names.get("measure." + name, name)
        if name not in [m[0] for m in self.measures]:
            for part in expression.split("{")[1:]:
                ref = part.split("}")[0]
                self.c(*ref.split(".")) if "." in ref else self.t(ref)
            out, rest = "", expression
            while "{" in rest:
                head, rest = rest.split("{", 1)
                ref, rest = rest.split("}", 1)
                out += head + (self.c(*ref.split(".")) if "." in ref else self.t(ref))
            self.measures.append((name, out + rest, self.t("Sales")))
        return f"[{name}]"

    def treatas(self, filters):
        return [f'TREATAS({{ "{v}" }}, {self.d(k)})' for k, v in filters]

    def booleans(self, filters):
        return [f'{self.d(k)} = "{v}"' for k, v in filters]

    def query(self, body, order=None, variables=()):
        head = [f"    MEASURE {home}[{n}] = {e}" for n, e, home in self.measures] + [f"    VAR {v}" for v in variables]
        text = ("DEFINE\n" + "\n".join(head) + "\n" if head else "") + "EVALUATE\n" + body
        return text + (f"\nORDER BY {order}" if order else "")


def call(expr, args):
    return f"CALCULATE({', '.join([expr] + args)})" if args else expr


def block(function, args):
    return function + "(\n    " + ",\n    ".join(args) + "\n)"


def say_filters(filters):
    return [f"{DIMS[k][2].capitalize()} = {v}" for k, v in filters]


def scope(filters):
    words = {"fy": "in {}", "category": "for {}", "country": "in {}", "channel": "through the {} channel",
             "region": "in the {} region", "color": "for {} products", "customer_country": "from customers in {}",
             "business_type": "from {} resellers", "subcategory": "for {}", "group": "in {}"}
    return "".join(" " + words[k].format(v) for k, v in filters)


def record(level, kind, ctx, questions, filters, outputs, sort, dax, columns, rows, key):
    if not rows or all(v is None for v in rows[0]):
        return None
    return {"level": level, "kind": kind, "questions": questions, "filters": filters, "output_columns": outputs,
            "sort": sort, "tables": ctx.tables, "columns": ctx.columns, "dax": dax,
            "gold_result": {"columns": columns, "rows": rows}, "key": repr(key)}


# ---------------------------------------------------------------- basic
def total(measures, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    labels = [MEASURES[m][1] for m in measures]
    pairs = []
    for m in measures:
        ref = ctx.m(m)
        pairs.append((ref[1:-1], call(ref, ctx.booleans(filters))))
    dax = ctx.query(block("ROW", [f'"{n}", {e}' for n, e in pairs]))
    what, s = " and ".join(labels), scope(filters)
    return record("basic", "total", ctx,
                  [f"What were total {what}{s}?" if measures[0] in ("sales", "cost", "margin") else f"What was the {what}{s}?",
                   f"Give me the {what}{s}.", f"I need one figure set: {what}{s}.", f"How much was the {what}{s}?" if len(measures) == 1 else f"Report {what}{s}."],
                  say_filters(filters), [n for n, _ in pairs], None, dax, [n for n, _ in pairs],
                  [[value(m, rows) for m in measures]], ("total", measures, sorted(filters)))


def by_dim(dims, measures, filters=(), names=None, order="dim"):
    ctx, rows = Ctx(names), where(ROWS, filters)
    cols = [ctx.d(d) for d in dims]
    refs = [ctx.m(m) for m in measures]
    args = cols + ctx.treatas(filters) + [f'"{r[1:-1]}", {r}' for r in refs]
    orderby = ", ".join(cols) if order == "dim" else f"{refs[0]} DESC"
    dax = ctx.query(block("SUMMARIZECOLUMNS", args), orderby)
    out = [[*k, *[value(m, v) for m in measures]] for k, v in group(rows, *dims).items()]
    out = [r for r in out if any(x is not None for x in r[len(dims):])]
    out.sort(key=(lambda r: [str(x) for x in r]) if order == "dim" else (lambda r: -(r[len(dims)] or 0)))
    what, by, s = " and ".join(MEASURES[m][1] for m in measures), " and ".join(DIMS[d][2] for d in dims), scope(filters)
    sort = "by " + by if order == "dim" else f"{refs[0][1:-1]} descending"
    return record("basic", "by_dim", ctx,
                  [f"Show {what} by {by}{s}.", f"What is the {what} for each {by}{s}?", f"Break down {what}{s} per {by}.",
                   f"I want to see {what} split by {by}{s}.", f"For every {by}, list the {what}{s}."],
                  say_filters(filters), [ctx.label(d) for d in dims] + [r[1:-1] for r in refs], sort, dax,
                  [ctx.label(d) for d in dims] + [r[1:-1] for r in refs], out, ("by_dim", dims, measures, sorted(filters), order))


def top_n(dim, measure, n, filters=(), bottom=False, names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, ref = ctx.d(dim), ctx.m(measure)
    name = ref[1:-1]
    table = block("SUMMARIZECOLUMNS", [col] + ctx.treatas(filters) + [f'"{name}", {ref}'])
    way = "ASC" if bottom else "DESC"
    dax = ctx.query(f"TOPN(\n{n},\n{table},\n{ref}, {way}\n)", f"{ref} {way}")
    out = sorted(([k[0], value(measure, v)] for k, v in group(rows, dim).items() if value(measure, v) is not None), key=lambda r: r[1] if bottom else -r[1])
    if len(out) <= n or abs(out[n - 1][1] - out[n][1]) < 1e-6:
        return None
    word, label, s = "bottom" if bottom else "top", DIMS[dim][2], scope(filters)
    what = MEASURES[measure][1]
    return record("basic", "bottom_n" if bottom else "top_n", ctx,
                  [f"What are the {word} {n} {label} values by {what}{s}?", f"List the {n} {label} entries with the {'lowest' if bottom else 'highest'} {what}{s}.",
                   f"Rank {label} by {what}{s} and keep the {word} {n}.", f"Which {n} {label} entries had the {'least' if bottom else 'most'} {what}{s}?"],
                  say_filters(filters) + [f"{word.capitalize()} {n}"], [ctx.label(dim), name], f"{name} {'ascending' if bottom else 'descending'}",
                  dax, [ctx.label(dim), name], out[:n], ("top", dim, measure, n, sorted(filters), bottom))


def lookup(sku, field, names=None):
    ctx = Ctx(names)
    p = next(p for p in PRODUCTS if p["SKU"] == sku)
    table = ctx.t("Product")
    dax = ctx.query(block("SELECTCOLUMNS", [f'FILTER({table}, {ctx.c("Product", "SKU")} = "{sku}")',
                                            f'"Product", {ctx.c("Product", "Product")}', f'"{field}", {ctx.c("Product", field)}']))
    v = p[field]
    if field in ("List Price", "Standard Cost"):
        v = float(v)
    return record("basic", "lookup", ctx,
                  [f"What is the {field.lower()} of the product with SKU {sku}?", f"Look up SKU {sku} and give me its {field.lower()}.",
                   f"For item {sku}, what {field.lower()} do we have?"],
                  [f"{ctx.col_name('Product', 'SKU')} = {sku}"], ["Product", field], None, dax, ["Product", field], [[p["Product"], v]], ("lookup", sku, field))


# ---------------------------------------------------------------- summarize and analyze
def share(dim, measure, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, ref = ctx.d(dim), ctx.m(measure)
    name = ref[1:-1]
    everything = f"CALCULATE({', '.join([ref, f'REMOVEFILTERS({ctx.t(DIMS[dim][0])})'] + ctx.booleans(filters))})"  # repeat the filters: TREATAS filters are lost in this denominator
    dax = ctx.query(block("SUMMARIZECOLUMNS", [col] + ctx.treatas(filters) + [f'"{name}", {ref}', f'"Share of Total", DIVIDE({ref}, {everything})']), f"{ref} DESC")
    all_ = value(measure, rows)
    out = sorted(([k[0], value(measure, v), value(measure, v) / all_] for k, v in group(rows, dim).items() if value(measure, v) is not None), key=lambda r: -r[1]) if rows else []
    label, what, s = DIMS[dim][2], MEASURES[measure][1], scope(filters)
    return record("summary", "share", ctx,
                  [f"What share of {what} does each {label} contribute{s}?", f"Show {what} by {label}{s} with each one's percentage of the total.",
                   f"How is {what}{s} distributed across {label} values, in value and percent?"],
                  say_filters(filters), [ctx.label(dim), name, "Share of Total"], f"{name} descending", dax,
                  [ctx.label(dim), name, "Share of Total"], out, ("share", dim, measure, sorted(filters)))


def top_per_group(outer, inner, measure, n, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    ocol, icol, ref = ctx.d(outer), ctx.d(inner), ctx.m(measure)
    name = ref[1:-1]
    inner_table = f'CALCULATETABLE({", ".join([f"ADDCOLUMNS(VALUES({icol}), " + chr(34) + name + chr(34) + f", {ref})"] + ctx.treatas(filters))})'
    body = block("GENERATE", [f"CALCULATETABLE({', '.join([f'VALUES({ocol})'] + ctx.treatas(filters))})" if filters else f"VALUES({ocol})",
                              f"TOPN({n}, FILTER({inner_table}, NOT ISBLANK({ref})), {ref}, DESC)"])
    body = body.replace(f"FILTER({inner_table}, NOT ISBLANK({ref}))", f"FILTER({inner_table}, NOT ISBLANK([{name}]))").replace(f"), {ref}, DESC)", f"), [{name}], DESC)")
    dax = ctx.query(body, f"{ocol}, [{name}] DESC")
    out = []
    for (o,), v in sorted(group(rows, outer).items(), key=lambda x: str(x[0])):
        ranked = sorted(([o, k[0], value(measure, w)] for k, w in group(v, inner).items() if value(measure, w) is not None), key=lambda r: -r[2])
        if len(ranked) > n and abs(ranked[n - 1][2] - ranked[n][2]) < 1e-6:
            return None
        out += ranked[:n]
    ol, il, what, s = DIMS[outer][2], DIMS[inner][2], MEASURES[measure][1], scope(filters)
    return record("summary", "top_per_group", ctx,
                  [f"For each {ol}, what are the top {n} {il} values by {what}{s}?", f"Within every {ol}, rank {il} by {what} and keep the best {n}{s}.",
                   f"Which {n} {il} entries lead in {what} inside each {ol}{s}?"],
                  say_filters(filters) + [f"Top {n} per {ctx.label(outer)}"], [ctx.label(outer), ctx.label(inner), name],
                  f"{ctx.label(outer)}, then {name} descending", dax, [ctx.label(outer), ctx.label(inner), name], out,
                  ("tpg", outer, inner, measure, n, sorted(filters)))


def monthly_avg(dim, measure, fy, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, [("fy", fy), *filters])
    col, ref, month = ctx.d(dim), ctx.m(measure), ctx.c("Date", "MonthKey")
    name = "Average Monthly " + ref[1:-1]
    dax = ctx.query(block("SUMMARIZECOLUMNS", [col] + ctx.treatas([("fy", fy), *filters]) + [f'"{name}", AVERAGEX(VALUES({month}), {ref})']), col)
    out = []
    for (k,), v in sorted(group(rows, dim).items(), key=lambda x: str(x[0])):
        vals = [value(measure, w) for w in group(v, "month").values()]
        vals = [x for x in vals if x is not None]
        out.append([k, sum(vals) / len(vals)])
    label, what, s = DIMS[dim][2], MEASURES[measure][1], scope(filters)
    return record("summary", "monthly_avg", ctx,
                  [f"What was the average monthly {what} per {label} in {fy}{s}?", f"Summarize {what} by month, then average it for each {label} ({fy}){s}.",
                   f"For {fy}, show each {label}'s typical month of {what}{s}."],
                  say_filters([("fy", fy), *filters]) + ["Average over months with sales"], [ctx.label(dim), name], "by " + label, dax,
                  [ctx.label(dim), name], out, ("mavg", dim, measure, fy, sorted(filters)))


def months_vs_average(measure, fy, filters=(), below=False, names=None):
    ctx, rows = Ctx(names), where(ROWS, [("fy", fy), *filters])
    ref, key, month = ctx.m(measure), ctx.c("Date", "MonthKey"), ctx.c("Date", "Month")
    name = ref[1:-1]
    table = block("SUMMARIZECOLUMNS", [key, month] + ctx.treatas([("fy", fy), *filters]) + [f'"{name}", {ref}'])
    op = "<" if below else ">"
    dax = ctx.query(f"FILTER(Monthly, [{name}] {op} AVERAGEX(Monthly, [{name}]))", key, ["Monthly =\n" + table])
    data = {k[0]: value(measure, v) for k, v in group(rows, "month").items() if value(measure, v) is not None}
    if not data:
        return None
    avg = sum(data.values()) / len(data)
    out = [[k, v] for k, v in sorted(data.items()) if (v < avg if below else v > avg)]
    what, s, word = MEASURES[measure][1], scope(filters), "below" if below else "above"
    return record("summary", "months_vs_average", ctx,
                  [f"Which months of {fy} had {what} {word} that year's monthly average{s}?", f"List {fy} months where {what} was {word} average{s}.",
                   f"Compare each month of {fy} with the average month and show those {word} it, using {what}{s}."],
                  say_filters([("fy", fy), *filters]), [ctx.col_name("Date", "MonthKey"), ctx.col_name("Date", "Month"), name], "by month", dax, [ctx.col_name("Date", "MonthKey"), name], out,
                  ("mva", measure, fy, sorted(filters), below))


def margin_table(dim, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col = ctx.d(dim)
    refs = [ctx.m(m) for m in ("sales", "margin", "margin_pct")]
    dax = ctx.query(block("SUMMARIZECOLUMNS", [col] + ctx.treatas(filters) + [f'"{r[1:-1]}", {r}' for r in refs]), f"{refs[2]} DESC")
    out = sorted(([k[0], value("sales", v), value("margin", v), value("margin_pct", v)] for k, v in group(rows, dim).items()), key=lambda r: -r[3])
    label, s = DIMS[dim][2], scope(filters)
    return record("summary", "margin_table", ctx,
                  [f"Show sales, margin and margin percentage by {label}{s}.", f"How profitable is each {label}{s}? Include sales, margin and margin %.",
                   f"Give me a profitability table per {label}{s}."],
                  say_filters(filters), [ctx.label(dim)] + [r[1:-1] for r in refs], "Margin % descending", dax,
                  [ctx.label(dim)] + [r[1:-1] for r in refs], out, ("margin", dim, sorted(filters)))


def above_threshold(dim, measure, limit, filters=(), count=False, names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, ref = ctx.d(dim), ctx.m(measure)
    name = ref[1:-1]
    table = block("SUMMARIZECOLUMNS", [col] + ctx.treatas(filters) + [f'"{name}", {ref}'])
    hits = sorted(([k[0], value(measure, v)] for k, v in group(rows, dim).items() if (value(measure, v) or 0) > limit), key=lambda r: -r[1])
    if not hits or len(hits) == len(group(rows, dim)):
        return None
    label, what, s = DIMS[dim][2], MEASURES[measure][1], scope(filters)
    if count:
        dax = ctx.query(f'ROW("Count", COUNTROWS(FILTER(Summary, [{name}] > {limit})))', None, ["Summary =\n" + table])
        qs = [f"How many {label} entries had {what} over {limit:,}{s}?", f"Count the {label} values whose {what} exceeds {limit:,}{s}."]
        outputs, out, sort = ["Count"], [[len(hits)]], None
    else:
        dax = ctx.query(f"FILTER(Summary, [{name}] > {limit})", f"[{name}] DESC", ["Summary =\n" + table])
        qs = [f"Which {label} entries had {what} over {limit:,}{s}?", f"List each {label} whose {what} exceeds {limit:,}{s}.",
              f"Show only the {label} values above {limit:,} in {what}{s}."]
        outputs, out, sort = [ctx.label(dim), name], hits, f"{name} descending"
    return record("summary", "count_above" if count else "above_threshold", ctx, qs,
                  say_filters(filters) + [f"{name} > {limit}"], outputs, sort, dax, outputs, out,
                  ("above", dim, measure, limit, sorted(filters), count))


def order_stats(dim, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, ref = ctx.d(dim), ctx.m("sales")
    order = ctx.c("Sales Order", "Sales Order")
    orders = f'ADDCOLUMNS(VALUES({order}), "@Sales", {ref})'
    dax = ctx.query(block("SUMMARIZECOLUMNS", [col] + ctx.treatas(filters) + [
        f'"Average Order Value", AVERAGEX({orders}, [@Sales])', f'"Largest Order", MAXX({orders}, [@Sales])']), col)
    out = []
    for (k,), v in sorted(group(rows, dim).items(), key=lambda x: str(x[0])):
        vals = [sum(r["sales"] for r in w) for w in group(v, "order").values()]
        out.append([k, sum(vals) / len(vals), max(vals)])
    label, s = DIMS[dim][2], scope(filters)
    return record("summary", "order_stats", ctx,
                  [f"What are the average and largest order values by {label}{s}?", f"Total each order first, then give the average and maximum per {label}{s}.",
                   f"Per {label}, how big is a typical order and the biggest one{s}?"],
                  say_filters(filters), [ctx.label(dim), "Average Order Value", "Largest Order"], "by " + label, dax,
                  [ctx.label(dim), "Average Order Value", "Largest Order"], out, ("orders", dim, sorted(filters)))


def concentration(dim, pct, filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    col, ref = ctx.d(dim), ctx.m("sales")
    table = f'CALCULATETABLE({", ".join([f"ADDCOLUMNS(VALUES({col}), " + chr(34) + "@Sales" + chr(34) + f", {ref})"] + ctx.treatas(filters))})'
    variables = [f"Items = FILTER({table}, NOT ISBLANK([@Sales]))", "GrandTotal = SUMX(Items, [@Sales])",
                 'Ranked = ADDCOLUMNS(Items, "@Before", VAR Mine = [@Sales] RETURN SUMX(FILTER(Items, [@Sales] > Mine), [@Sales]))']
    dax = ctx.query(block("ROW", [f'"Items Needed", COUNTROWS(FILTER(Ranked, [@Before] < {pct / 100} * GrandTotal))', '"All Items", COUNTROWS(Items)']), None, variables)
    vals = sorted((value("sales", v) for v in group(rows, dim).values()), reverse=True)
    if len(vals) < 5 or len(set(round(v, 6) for v in vals)) < len(vals) * 0.98:
        return None
    running, need = 0, 0
    for v in vals:
        if running < pct / 100 * sum(vals):
            need += 1
        running += v
    label, s = DIMS[dim][2], scope(filters)
    return record("summary", "concentration", ctx,
                  [f"How many {label} entries make up {pct}% of sales{s}?", f"What number of top {label} values is needed to reach {pct} percent of sales{s}?",
                   f"Check sales concentration{s}: how few {label} entries cover {pct}%?"],
                  say_filters(filters) + [f"Cumulative share = {pct}%"], ["Items Needed", "All Items"], None, dax,
                  ["Items Needed", "All Items"], [[need, len(vals)]], ("conc", dim, pct, sorted(filters)))


def _spans():
    spans = {}
    for r in ROWS:
        if r["customer"] != -1:
            a, b = spans.get(r["customer"], (r["month"], r["month"]))
            spans[r["customer"]] = (min(a, r["month"]), max(b, r["month"]))
    return spans


SPANS = functools.lru_cache(None)(_spans)


def cohort(start, end, with_return, names=None):
    """start/end are yyyymm month numbers."""
    ctx = Ctx(names)
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    first, last = start * 100 + 1, end * 100 + calendar.monthrange(end // 100, end % 100)[1]
    variables = [f'Customers = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@FirstKey", CALCULATE(MIN({dk})), "@LastKey", CALCULATE(MAX({dk})))',
                 f'Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= {first} && [@FirstKey] <= {last}), "Cohort Month", INT([@FirstKey] / 100), "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))']
    members = {}
    for a, b in SPANS().values():
        if start <= a <= end:
            members.setdefault(a, []).append(b > a)
    if with_return:
        body = 'ADDCOLUMNS(\n    GROUPBY(Cohorts, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),\n    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])\n)'
        outputs = ["Cohort Month", "Cohort Size", "Returned Customers", "Return Rate"]
        out = [[k, len(v), sum(v), sum(v) / len(v)] for k, v in sorted(members.items())]
        qs = [f"For customers who first bought between {start} and {end}, what share of each monthly cohort came back later?",
              f"Build monthly acquisition cohorts from {start} to {end} and show their return rate.",
              f"Of the new customers in each month ({start} to {end}), how many ordered again in a later month?"]
    else:
        body = 'GROUPBY(Cohorts, [Cohort Month], "New Customers", SUMX(CURRENTGROUP(), 1))'
        outputs = ["Cohort Month", "New Customers"]
        out = [[k, len(v)] for k, v in sorted(members.items())]
        qs = [f"How many new customers did we get each month from {start} to {end}?", f"Count first-time buyers by month, {start} through {end}.",
              f"Show customer acquisition per month between {start} and {end}."]
    dax = ctx.query(body, "[Cohort Month]", variables)
    filters = [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1"] + (["Returned = any order in a later month"] if with_return else [])
    return record("summary", "cohort_return" if with_return else "cohort_new", ctx, qs, filters, outputs, "by month", dax, outputs, out,
                  ("cohort", start, end, with_return))


def repeat_customers(filters=(), names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    ck, ref = ctx.c("Sales", "CustomerKey"), ctx.m("orders")
    inner = ", ".join([f"VALUES({ck})", f"{ck} <> -1"] + ctx.treatas(filters))
    variables = [f'PerCustomer = ADDCOLUMNS(CALCULATETABLE({inner}), "@Orders", CALCULATE({", ".join([ref] + ctx.treatas(filters))}))']
    dax = ctx.query(block("ROW", ['"Repeat Customers", COUNTROWS(FILTER(PerCustomer, [@Orders] > 1))',
                                  '"Repeat Share", DIVIDE(COUNTROWS(FILTER(PerCustomer, [@Orders] > 1)), COUNTROWS(PerCustomer))']), None, variables)
    counts = [len({r["order"] for r in v}) for (k,), v in group(rows, "customer").items() if k != -1]
    rep = sum(c > 1 for c in counts)
    if not rep:
        return None
    s = scope(filters)
    return record("summary", "repeat_customers", ctx,
                  [f"How many customers ordered more than once{s}, and what share is that?", f"What is our repeat customer count and rate{s}?",
                   f"Count buyers with at least two orders{s} and give their percentage."],
                  say_filters(filters) + [f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1"], ["Repeat Customers", "Repeat Share"], None, dax,
                  ["Repeat Customers", "Repeat Share"], [[rep, rep / len(counts)]], ("repeat", sorted(filters)))


# ---------------------------------------------------------------- time comparisons
def dax_date(d):
    return f"DATE({d.year},{d.month},{d.day})"


def months_back(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 - n, 12)
    last = calendar.monthrange(y, m + 1)[1]
    return D.date(y, m + 1, last if d.day == calendar.monthrange(d.year, d.month)[1] else min(d.day, last))


def periods(grain, anchor):
    """(current, previous) date ranges plus labels for a comparison anchored on a date."""
    day = D.timedelta(1)
    if grain == "day_vs_last_week":
        return (anchor, anchor), (anchor - 7 * day, anchor - 7 * day), "Current Day", "Same Day Last Week"
    if grain == "day_vs_last_month":
        p = months_back(anchor, 1)
        return (anchor, anchor), (p, p), "Current Day", "Same Day Last Month"
    if grain == "day_vs_last_year":
        p = months_back(anchor, 12)
        return (anchor, anchor), (p, p), "Current Day", "Same Day Last Year"
    if grain == "week":  # anchor = last day (Sunday) of the week
        return (anchor - 6 * day, anchor), (anchor - 13 * day, anchor - 7 * day), "Current Week", "Previous Week"
    if grain in ("month", "quarter"):  # anchor = last day of the period
        n = 1 if grain == "month" else 3
        cur = (months_back(anchor, n) + day, anchor)
        prev_end = months_back(anchor, n)
        return cur, (months_back(prev_end, n) + day, prev_end), f"Current {grain.title()}", f"Previous {grain.title()}"
    if grain == "month_yoy":
        cur = (anchor.replace(day=1), anchor)
        return cur, (months_back(cur[0], 12), months_back(anchor, 12)), "Current Period", "Same Period Last Year"
    if grain == "fytd":
        cur = (D.date(anchor.year - (anchor.month < 7), 7, 1), anchor)
        return cur, (months_back(cur[0], 12), months_back(anchor, 12)), "Fiscal YTD", "Prior Fiscal YTD"
    raise KeyError(grain)


def say_period(p):
    return str(p[0]) if p[0] == p[1] else f"{p[0]} to {p[1]}"


def compare(grain, anchor, measure, filters=(), dim=None, names=None):
    ctx, rows = Ctx(names), where(ROWS, filters)
    cur, prev, lc, lp = periods(grain, anchor)
    ref, date = ctx.m(measure), ctx.c("Date", "Date")

    def window(p):
        return f"{date} = {dax_date(p[0])}" if p[0] == p[1] else f"DATESBETWEEN({date}, {dax_date(p[0])}, {dax_date(p[1])})"

    args = {p: call(ref, [window(p)] + ctx.booleans(filters)) for p in (cur, prev)}
    variables = [f"CurrentValue = {args[cur]}", f"PreviousValue = {args[prev]}"]
    growth = "DIVIDE(CurrentValue - PreviousValue, PreviousValue)"
    what, s = MEASURES[measure][1], scope(filters)
    cv = lambda v: value(measure, between(v, *cur))
    pv = lambda v: value(measure, between(v, *prev))
    rate = lambda c, p: None if p is None else ((c or 0) - p) / p
    if dim is None:
        c, p = cv(rows), pv(rows)
        if c is None or p is None:
            return None
        dax = ctx.query(block("ROW", [f'"{lc}", CurrentValue', f'"{lp}", PreviousValue', f'"Growth %", {growth}']), None, variables)
        outputs, out, sort, front = [lc, lp, "Growth %"], [[c, p, rate(c, p)]], None, ""
    else:
        col = ctx.d(dim)
        measures_vars = f"VAR CurrentValue = {args[cur]}\n        VAR PreviousValue = {args[prev]}\n        RETURN {growth}"
        dax = ctx.query(block("SUMMARIZECOLUMNS", [col, f'"{lc}", {args[cur]}', f'"{lp}", {args[prev]}', f'"Growth %",\n        {measures_vars}']), col)
        outputs, sort = [ctx.label(dim), lc, lp, "Growth %"], "by " + DIMS[dim][2]
        out = [[k[0], cv(v), pv(v), rate(cv(v), pv(v))] for k, v in sorted(group(rows, dim).items(), key=lambda x: str(x[0]))]
        out = [r for r in out if r[1] is not None or r[2] is not None]
        front = f" by {DIMS[dim][2]}"
    a, b = say_period(cur), say_period(prev)
    return record("time", "compare_" + grain + ("_by" if dim else ""), ctx,
                  [f"Compare {what}{front} for {a} with {b}{s}, including growth.", f"How did {what}{front} in {a} change against {b}{s}?",
                   f"Show {lc.lower()} versus {lp.lower()} {what}{front}{s}, taking the current period as {a}.",
                   f"What is the growth in {what}{front}{s}: {a} compared to {b}?"],
                  say_filters(filters) + [f"Current = {a}", f"Previous = {b}"], outputs, sort, dax, outputs, out,
                  ("cmp", grain, str(anchor), measure, sorted(filters), dim))


def month_series(measure, start, end, mode, filters=(), names=None):
    """mode: prev_month, prev_year, rolling3, rolling6, ytd. start/end are first and last day."""
    ctx, rows = Ctx(names), where(ROWS, filters)
    ref, key, month, date = ctx.m(measure), ctx.c("Date", "MonthKey"), ctx.c("Date", "Month"), ctx.c("Date", "Date")
    name, table = ref[1:-1], ctx.t("Date")
    data = {k[0]: value(measure, v) for k, v in group(rows, "month").items() if value(measure, v) is not None}
    first, last = start.year * 100 + start.month, end.year * 100 + end.month
    wanted = [m for m in sorted(data) if first <= m <= last]
    if len(wanted) < 2:
        return None
    # SUMMARIZECOLUMNS also returns months without sales when another column (rolling or previous) has a value.
    every = [y * 100 + m for y in range(first // 100, last // 100 + 1) for m in range(1, 13) if first <= y * 100 + m <= last]
    shift = lambda m, n: ((m // 100) * 12 + m % 100 - 1 - n) // 12 * 100 + ((m // 100) * 12 + m % 100 - 1 - n) % 12 + 1
    args = [key, month, f"DATESBETWEEN({date}, {dax_date(start)}, {dax_date(end)})"] + ctx.treatas(filters) + [f'"{name}", {ref}']
    what, s = MEASURES[measure][1], scope(filters)
    a = f"{start} to {end}"
    if mode in ("prev_month", "prev_year"):
        unit, n, label = ("MONTH", 1, "Previous Month") if mode == "prev_month" else ("YEAR", 12, "Previous Year")
        before = f"CALCULATE({ref}, DATEADD({date}, -1, {unit}), REMOVEFILTERS({table}))"
        args += [f'"{label}", {before}', f'"Growth %",\n        VAR PreviousValue = {before}\n        RETURN DIVIDE({ref} - PreviousValue, PreviousValue)']
        out = [[m, data[m], data.get(shift(m, n)), None if data.get(shift(m, n)) is None else (data[m] - data[shift(m, n)]) / data[shift(m, n)]] for m in wanted]
        if all(r[2] is None for r in out):
            return None
        out = [[m, data.get(m), data.get(shift(m, n)), None if data.get(shift(m, n)) is None else ((data.get(m) or 0) - data[shift(m, n)]) / data[shift(m, n)]] for m in every]
        outputs = [ctx.col_name("Date", "MonthKey"), ctx.col_name("Date", "Month"), name, label, "Growth %"]
        short = "month-over-month" if n == 1 else "year-over-year"
        qs = [f"Show monthly {what} from {a} with {short} growth{s}.", f"For each month between {start} and {end}, compare {what} to the {label.lower().replace('previous', 'previous')}{s}.",
              f"Give me the {short} trend of {what}{s}, {a}."]
        filt = [f"Previous = {label.lower()}"]
    elif mode.startswith("rolling"):
        n = int(mode[-1])
        label = f"Rolling {n}M Average"
        args += [f'"{label}", CALCULATE(AVERAGEX(VALUES({key}), {ref}), DATESINPERIOD({date}, MAX({date}), -{n}, MONTH), REMOVEFILTERS({table}))']
        out = []
        for m in every:
            vals = [data[x] for x in (shift(m, i) for i in range(n)) if x in data]
            out.append([m, data.get(m), sum(vals) / len(vals) if vals else None])
        outputs = [ctx.col_name("Date", "MonthKey"), ctx.col_name("Date", "Month"), name, label]
        qs = [f"Show monthly {what} from {a} with a {n}-month rolling average{s}.", f"Smooth {what} over {n} months for {a}{s}, keeping the monthly value too.",
              f"What is the trailing {n}-month average of {what} for each month, {a}{s}?"]
        filt = [f"Window = current month and {n - 1} before"]
    else:
        label = "Fiscal YTD"
        args += [f'"{label}", CALCULATE({ref}, DATESYTD({date}, "6/30"), REMOVEFILTERS({table}))']
        # recomputed from the rows: distinct counts and ratios do not add up across months
        fiscal = lambda x: x // 100 + (x % 100 >= 7)
        out = [[m, data.get(m), value(measure, [r for r in rows if fiscal(r["month"]) == fiscal(m) and r["month"] <= m])] for m in every]
        outputs = [ctx.col_name("Date", "MonthKey"), ctx.col_name("Date", "Month"), name, label]
        qs = [f"Show monthly {what} from {a} with the fiscal year-to-date running total{s}.", f"For {a}, list each month's {what} and how it accumulates over the fiscal year{s}."]
        filt = ["Fiscal year starts 1 July"]
    out = [r for r in out if any(v is not None for v in r[1:])]
    dax = ctx.query(block("SUMMARIZECOLUMNS", args), key)
    return record("time", "series_" + mode, ctx, qs, say_filters(filters) + [f"Date from {start} to {end}"] + filt, outputs, "by month", dax,
                  [c for c in outputs if c != ctx.col_name("Date", "Month")], out, ("series", measure, str(start), str(end), mode, sorted(filters)))


# ---------------------------------------------------------------- cohort family
def mname(m):
    return f"{calendar.month_name[m % 100]} {m // 100}"


def span(a, b):
    return mname(a) if a == b else f"{mname(a)} to {mname(b)}"


def cohort_members(start, end):
    """first-order month -> customers whose first order falls in start..end"""
    members = collections.defaultdict(list)
    for c, lines in customer_orders().items():
        if start <= first_month(lines) <= end:
            members[first_month(lines)].append(c)
    return members


def first_key_table(ctx, start, end, extra=""):
    ck, dk = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey")
    return [f'Customers = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@FirstKey", CALCULATE(MIN({dk})){extra})',
            f"Cohorts = FILTER(Customers, [@FirstKey] >= {start * 100 + 1} && [@FirstKey] <= {end * 100 + 31})"], ck, dk


def cohort_retention(start, end, offsets, step=1, names=None):
    ctx = Ctx(names)
    ck, dk, sales = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey"), ctx.t("Sales")
    if shift(end, offsets) > LAST_FULL_MONTH:
        return None
    members = cohort_members(start, end)
    if not members:
        return None
    months = {c: {r["month"] for r in lines} for c, lines in customer_orders().items()}
    rows = []
    for cm in sorted(members):
        for off in range(0, offsets + 1, step):
            active = sum(shift(cm, off) in months[c] for c in members[cm])
            rows.append([cm, off, len(members[cm]), active, active / len(members[cm])])
    if not any(r[3] for r in rows if r[1] > 0):
        return None  # a grid that is all zeros after the first month teaches nothing
    variables = [
        f'Customers = ADDCOLUMNS(CALCULATETABLE(VALUES({ck}), {ck} <> -1), "@FirstMonth", INT(CALCULATE(MIN({dk})) / 100))',
        f"Cohorts = FILTER(Customers, [@FirstMonth] >= {start} && [@FirstMonth] <= {end})",
        'CohortMonths = DISTINCT(SELECTCOLUMNS(Cohorts, "Cohort Month", [@FirstMonth]))',
        f'Grid = GENERATE(CohortMonths, SELECTCOLUMNS(GENERATESERIES(0, {offsets}, {step}), "Months Since First Order", [Value]))',
        'Result = ADDCOLUMNS(Grid, "@Size", COUNTROWS(FILTER(Cohorts, [@FirstMonth] = [Cohort Month])), "@Active", SUMX(FILTER(Cohorts, [@FirstMonth] = [Cohort Month]),'
        ' VAR Index = INT([Cohort Month] / 100) * 12 + MOD([Cohort Month], 100) - 1 + [Months Since First Order]'
        ' VAR Target = INT(Index / 12) * 100 + MOD(Index, 12) + 1'
        f' RETURN IF(CALCULATE(COUNTROWS({sales}), {dk} >= Target * 100 + 1, {dk} <= Target * 100 + 31) > 0, 1, 0)))']
    outputs = ["Cohort Month", "Months Since First Order", "Cohort Size", "Active Customers", "Retention Rate"]
    dax = ctx.query('SELECTCOLUMNS(Result, "Cohort Month", [Cohort Month], "Months Since First Order", [Months Since First Order], '
                    '"Cohort Size", [@Size], "Active Customers", [@Active], "Retention Rate", DIVIDE([@Active], [@Size]))',
                    "[Cohort Month], [Months Since First Order]", variables)
    a = span(start, end)
    points = ", ".join(str(o) for o in range(0, offsets + 1, step))
    return record("summary", "cohort_retention", ctx,
                  [f"Build a cohort retention grid for customers first acquired {a}, checking months {points} after their first order.",
                   f"For each acquisition month ({a}), how many customers were still ordering {points} months later, and what share of the cohort is that?",
                   f"Show retention by months since first order ({points}) for the {a} cohorts.",
                   f"I need a cohort retention matrix: acquisition months {a}, checkpoints at months {points}, with counts and percentages."],
                  [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1",
                   f"Months since first order: {points} (0 = month of first order)", "Active = at least one order in that month"],
                  outputs, "cohort month, then months since first order", dax, outputs, rows, ("cohort_retention", start, end, offsets, step))


def cohort_revenue(start, end, window=None, names=None):
    ctx = Ctx(names)
    amount = ctx.c("Sales", "Sales Amount")
    if window and shift(end, window - 1) > LAST_FULL_MONTH:
        return None
    members = cohort_members(start, end)
    if not members:
        return None
    rows = []
    for cm in sorted(members):
        limit = shift(cm, window - 1) if window else None
        total = sum(r["sales"] for c in members[cm] for r in customer_orders()[c] if limit is None or r["month"] <= limit)
        rows.append([cm, len(members[cm]), total, total / len(members[cm])])
    variables, ck, dk = first_key_table(ctx, start, end)
    if window:
        sales_expr = (f'VAR FirstMonth = INT([@FirstKey] / 100) VAR Index = INT(FirstMonth / 100) * 12 + MOD(FirstMonth, 100) - 1 + {window - 1}'
                      f' VAR Limit = (INT(Index / 12) * 100 + MOD(Index, 12) + 1) * 100 + 31 RETURN CALCULATE(SUM({amount}), {dk} <= Limit)')
    else:
        sales_expr = f"CALCULATE(SUM({amount}))"
    variables += [f'Revenue = ADDCOLUMNS(Cohorts, "@Sales", {sales_expr})',
                  'Lines = SELECTCOLUMNS(Revenue, "Cohort Month", INT([@FirstKey] / 100), "Customer Sales", [@Sales])']
    outputs = ["Cohort Month", "Cohort Size", "Cohort Sales", "Sales per Customer"]
    dax = ctx.query('ADDCOLUMNS(\n    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Cohort Sales", SUMX(CURRENTGROUP(), [Customer Sales])),\n'
                    '    "Sales per Customer", DIVIDE([Cohort Sales], [Cohort Size])\n)', "[Cohort Month]", variables)
    a = span(start, end)
    if window:
        qs = [f"How much did each acquisition cohort ({a}) spend in its first {window} months, in total and per customer?",
              f"For customers first acquired {a}, show cohort size, sales in the first {window} months including the first order month, and sales per customer.",
              f"Compare early revenue by acquisition month ({a}): sales within {window} months of the first order, total and per customer.",
              f"What is the {window}-month revenue per customer for each cohort from {a}?"]
        filt = [f"Sales within the first {window} months (first order month = month 1)"]
    else:
        qs = [f"What revenue did each acquisition cohort ({a}) generate in total, and how much per customer?",
              f"For customers first acquired {a}, show cohort size, total sales to date and sales per customer.",
              f"Compare lifetime revenue by acquisition month ({a}): total and per customer.",
              f"Which acquisition months ({a}) brought the most revenue per customer so far?"]
        filt = ["All sales to date"]
    return record("summary", "cohort_revenue", ctx, qs,
                  [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1"] + filt,
                  outputs, "by cohort month", dax, outputs, rows, ("cohort_revenue", start, end, window))


def cohort_segment(start, end, names=None):
    ctx = Ctx(names)
    ck, dk, country = ctx.c("Sales", "CustomerKey"), ctx.c("Sales", "OrderDateKey"), ctx.c("Customer", "Country-Region")
    sales = ctx.t("Sales")
    groups = collections.defaultdict(list)
    for c, lines in customer_orders().items():
        if start <= first_month(lines) <= end:
            groups[(first_month(lines), lines[0]["customer_country"])].append(lines[-1]["month"] > first_month(lines))
    if not groups:
        return None
    rows = [[m, seg, len(v), sum(v), sum(v) / len(v)] for (m, seg), v in sorted(groups.items())]
    variables = [
        f'Customers = ADDCOLUMNS(SUMMARIZE(CALCULATETABLE({sales}, {ck} <> -1), {ck}, {country}), "@FirstKey", CALCULATE(MIN({dk})), "@LastKey", CALCULATE(MAX({dk})))',
        f'Cohorts = SELECTCOLUMNS(FILTER(Customers, [@FirstKey] >= {start * 100 + 1} && [@FirstKey] <= {end * 100 + 31}), "Cohort Month", INT([@FirstKey] / 100),'
        f' "Segment", {country}, "Returned", IF(INT([@LastKey] / 100) > INT([@FirstKey] / 100), 1, 0))']
    outputs = ["Cohort Month", "Segment", "Cohort Size", "Returned Customers", "Return Rate"]
    dax = ctx.query('ADDCOLUMNS(\n    GROUPBY(Cohorts, [Cohort Month], [Segment], "Cohort Size", SUMX(CURRENTGROUP(), 1), "Returned Customers", SUMX(CURRENTGROUP(), [Returned])),\n'
                    '    "Return Rate", DIVIDE([Returned Customers], [Cohort Size])\n)', "[Cohort Month], [Segment]", variables)
    a = span(start, end)
    return record("summary", "cohort_segment", ctx,
                  [f"Show the acquisition cohorts from {a} split by customer country: size, how many came back later, and the return rate.",
                   f"For customers first acquired {a}, compare return rates by country within each cohort month.",
                   f"Break the {a} cohorts down by customer country and give cohort size and share who ordered again in a later month.",
                   f"Which countries have the best return rate among customers acquired {a}? Show it per cohort month."],
                  [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1",
                   "Segment = customer country", "Returned = any order in a later month"],
                  outputs, "cohort month, then segment", dax, outputs, rows, ("cohort_segment", start, end))


def cohort_window(start, end, days, names=None):
    ctx = Ctx(names)
    end_day = D.date(end // 100, end % 100, calendar.monthrange(end // 100, end % 100)[1])
    if end_day + D.timedelta(days) > DATA_END:
        return None
    groups = collections.defaultdict(list)
    for c, lines in customer_orders().items():
        if start <= first_month(lines) <= end:
            first = lines[0]["date"]
            groups[first_month(lines)].append(any(first < r["date"] <= first + D.timedelta(days) for r in lines))
    if not groups:
        return None
    rows = [[m, len(v), sum(v), sum(v) / len(v)] for m, v in sorted(groups.items())]
    if not any(r[2] for r in rows):
        return None
    variables, ck, dk = first_key_table(ctx, start, end)
    sales = ctx.t("Sales")
    variables += [
        'Flagged = ADDCOLUMNS(Cohorts, "@Back", VAR FirstKey = [@FirstKey]'
        f' VAR Cutoff = DATE(INT(FirstKey / 10000), MOD(INT(FirstKey / 100), 100), MOD(FirstKey, 100)) + {days}'
        ' VAR CutoffKey = YEAR(Cutoff) * 10000 + MONTH(Cutoff) * 100 + DAY(Cutoff)'
        f' RETURN IF(CALCULATE(COUNTROWS({sales}), {dk} > FirstKey, {dk} <= CutoffKey) > 0, 1, 0))',
        'Lines = SELECTCOLUMNS(Flagged, "Cohort Month", INT([@FirstKey] / 100), "Returned", [@Back])']
    label = f"Returned Within {days} Days"
    outputs = ["Cohort Month", "Cohort Size", label, "Return Rate"]
    dax = ctx.query(f'ADDCOLUMNS(\n    GROUPBY(Lines, [Cohort Month], "Cohort Size", SUMX(CURRENTGROUP(), 1), "{label}", SUMX(CURRENTGROUP(), [Returned])),\n'
                    f'    "Return Rate", DIVIDE([{label}], [Cohort Size])\n)', "[Cohort Month]", variables)
    a = span(start, end)
    return record("summary", "cohort_window", ctx,
                  [f"What share of customers acquired {a} placed another order within {days} days of their first order?",
                   f"For each acquisition month ({a}), how many customers came back within {days} days, and what is the rate?",
                   f"Show the {days}-day repeat rate by cohort for customers first acquired {a}.",
                   f"Per cohort month ({a}), count customers whose second order came within {days} days of the first."],
                  [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1",
                   f"Returned = an order on a later day, up to {days} days after the first order day"],
                  outputs, "by cohort month", dax, outputs, rows, ("cohort_window", start, end, days))


def cohort_interval(start, end, names=None):
    ctx = Ctx(names)
    import statistics
    gaps = collections.defaultdict(list)
    for c, lines in customer_orders().items():
        if start <= first_month(lines) <= end:
            later = [r["date"] for r in lines if r["date"] > lines[0]["date"]]
            if later:
                gaps[first_month(lines)].append((min(later) - lines[0]["date"]).days)
    if not gaps:
        return None
    rows = [[m, len(v), sum(v) / len(v), statistics.median(v)] for m, v in sorted(gaps.items())]
    variables, ck, dk = first_key_table(ctx, start, end)
    date_of = lambda col: f"DATE(INT({col} / 10000), MOD(INT({col} / 100), 100), MOD({col}, 100))"
    variables += [
        f'Repeat = ADDCOLUMNS(Cohorts, "@SecondKey", VAR FirstKey = [@FirstKey] RETURN CALCULATE(MIN({dk}), {dk} > FirstKey))',
        f'Gaps = SELECTCOLUMNS(FILTER(Repeat, NOT ISBLANK([@SecondKey])), "Gap Month", INT([@FirstKey] / 100), '
        f'"Days to Repeat", DATEDIFF({date_of("[@FirstKey]")}, {date_of("[@SecondKey]")}, DAY))',
        'CohortMonths = DISTINCT(SELECTCOLUMNS(Gaps, "Cohort Month", [Gap Month]))']
    outputs = ["Cohort Month", "Repeat Customers", "Average Days to Repeat", "Median Days to Repeat"]
    of = "VAR ThisMonth = [Cohort Month] VAR Mine = FILTER(Gaps, [Gap Month] = ThisMonth) RETURN "
    dax = ctx.query(f'ADDCOLUMNS(\n    CohortMonths,\n    "Repeat Customers", {of}COUNTROWS(Mine),\n    "Average Days to Repeat", {of}AVERAGEX(Mine, [Days to Repeat]),\n'
                    f'    "Median Days to Repeat", {of}MEDIANX(Mine, [Days to Repeat])\n)', "[Cohort Month]", variables)
    a = span(start, end)
    return record("summary", "cohort_interval", ctx,
                  [f"For customers acquired {a}, how many days pass before their second order? Give the average and median per cohort.",
                   f"How quickly do customers from the {a} cohorts order again? Show repeat customers and the average and median days to the second order.",
                   f"Per acquisition month ({a}), what is the typical gap in days between the first and second order?",
                   f"Measure the repeat-purchase interval by cohort ({a}): number who repeated, mean and median days."],
                  [f"First order month from {start} to {end}", f"Exclude {ctx.col_name('Sales', 'CustomerKey')} -1",
                   "Second order = first order on a later day", "Only customers who ordered again by the end of the data"],
                  outputs, "by cohort month", dax, outputs, rows, ("cohort_interval", start, end))


def _plain(x):
    return x.isoformat() if isinstance(x, D.date) else x


def traced(fn):
    @functools.wraps(fn)
    def wrap(*args, **kwargs):
        record_ = fn(*args, **kwargs)
        if record_ is not None and "names" not in kwargs:
            record_["call"] = {"fn": fn.__name__, "args": [_plain(a) for a in args], "kwargs": kwargs,
                               "dates": [i for i, a in enumerate(args) if isinstance(a, D.date)]}
        return record_
    return wrap


for _name in ("total", "by_dim", "top_n", "lookup", "share", "top_per_group", "monthly_avg", "months_vs_average", "margin_table",
              "above_threshold", "order_stats", "concentration", "cohort", "repeat_customers", "compare", "month_series",
              "cohort_retention", "cohort_revenue", "cohort_segment", "cohort_window", "cohort_interval"):
    globals()[_name] = traced(globals()[_name])


def replay(call, names=None):
    args = [D.date.fromisoformat(a) if i in call["dates"] else a for i, a in enumerate(call["args"])]
    return globals()[call["fn"]](*args, **call["kwargs"], names=names or {})
