"""Batch 4a: family 18, price, volume and mix. One pinned definition at product (name) level, comparing period 0 (earlier) with period 1.
Price effect = sum((P1-P0) x Q1); volume = (sumQ1/sumQ0 - 1) x sumR0; mix = sum(P0 x (Q1 - Q0 x sumQ1/sumQ0)), all over products sold in both periods.
Products sold in only one period form 'New / Discontinued'. The four lines add up to the total change in sales.
"""
import builders2 as B2
from builders import Ctx, record, say_filters, scope
from builders2 import traced, period_conds, period_words, in_period
from reference import ROWS, where


def _effects(rows, p0, p1):
    agg = {}
    for r in rows:
        for i, p in enumerate((p0, p1)):
            if in_period(r, p):
                a = agg.setdefault(r["product"], [0.0, 0.0, 0.0, 0.0])
                a[2 * i] += r["qty"]; a[2 * i + 1] += r["sales"]
    both = {k: v for k, v in agg.items() if v[0] > 0 and v[2] > 0}
    if len(both) < 5:
        return None
    tq0, tq1 = sum(v[0] for v in both.values()), sum(v[2] for v in both.values())
    tr0 = sum(v[1] for v in both.values())
    price = sum((v[3] / v[2] - v[1] / v[0]) * v[2] for v in both.values())
    volume = (tq1 / tq0 - 1) * tr0
    mix = sum(v[1] / v[0] * (v[2] - v[0] * tq1 / tq0) for v in both.values())
    new = sum(v[3] for k, v in agg.items() if k not in both) - sum(v[1] for k, v in agg.items() if k not in both)
    total = sum(v[3] - v[1] for v in agg.values())
    return price, volume, mix, new, total


def _variables(ctx, p0, p1, filters):
    prod, qty, sales = ctx.d("product"), ctx.c("Sales", "Order Quantity"), ctx.c("Sales", "Sales Amount")
    c0, c1 = ", ".join(period_conds(ctx, p0)), ", ".join(period_conds(ctx, p1))
    base = f"VALUES({prod})"
    if filters:
        base = f"CALCULATETABLE({base}, {', '.join(ctx.treatas(filters))})"
    tr = "".join(", " + t for t in ctx.treatas(filters))
    return [f'PerProduct = ADDCOLUMNS({base}, "@Q0", CALCULATE(SUM({qty}), {c0}{tr}), "@R0", CALCULATE(SUM({sales}), {c0}{tr}), "@Q1", CALCULATE(SUM({qty}), {c1}{tr}), "@R1", CALCULATE(SUM({sales}), {c1}{tr}))',
            "Both = FILTER(PerProduct, [@Q0] > 0 && [@Q1] > 0)",
            "SumQ0 = SUMX(Both, [@Q0])", "SumQ1 = SUMX(Both, [@Q1])", "SumR0 = SUMX(Both, [@R0])"]


EXPR = {"Price Effect": "SUMX(Both, ([@R1] / [@Q1] - [@R0] / [@Q0]) * [@Q1])",
        "Volume Effect": "(DIVIDE(SumQ1, SumQ0) - 1) * SumR0",
        "Mix Effect": "SUMX(Both, [@R0] / [@Q0] * ([@Q1] - [@Q0] * DIVIDE(SumQ1, SumQ0)))",
        "New / Discontinued": "SUMX(FILTER(PerProduct, NOT ([@Q0] > 0 && [@Q1] > 0)), [@R1] - [@R0])"}
DEFN = ["Price effect = sum over products sold in both periods of (price per unit later - earlier) x later units",
        "Volume effect = (total later units / total earlier units - 1) x earlier sales, over products sold in both periods",
        "Mix effect = sum of earlier price per unit x (later units - earlier units x total unit growth factor)",
        "Products sold in only one period are shown as New / Discontinued; all lines add up to the total change in sales"]


def _pvm(kind, which, p0, p1, filters, names):
    ctx, rows = Ctx(names), where(ROWS, filters)
    eff = _effects(rows, p0, p1)
    if eff is None:
        return None
    price, volume, mix, new, total = eff
    s = scope(filters)
    vals = {"Price Effect": price, "Volume Effect": volume, "Mix Effect": mix, "New / Discontinued": new}
    variables = _variables(ctx, p0, p1, filters)
    words = f"between {period_words(p0)[3:]} and {period_words(p1)[3:]}" if p0[0] == "fy" else f"from {period_words(p0)[3:]} to {period_words(p1)[3:]}"
    ps = f"{words}{s}"
    if which == "all":
        parts = [f'ROW("Effect", "{n}", "Amount", {e})' for n, e in EXPR.items()]
        parts.append('ROW("Effect", "Total Change", "Amount", SUMX(PerProduct, [@R1] - [@R0]))')
        dax = ctx.query("UNION(\n    " + ",\n    ".join(parts) + "\n)", None, variables)
        cols = ["Effect", "Amount"]
        out = [[n, v] for n, v in vals.items()] + [["Total Change", total]]
        qs = [f"Break the change in sales {ps} into price, volume, mix and new or discontinued products.",
              f"How much of the sales change {ps} came from price, from volume, from mix, and from new or discontinued products? Include the total change.",
              f"Give a price-volume-mix bridge for sales {ps}."]
        sort, outs = "as listed", cols
    else:
        name = {"price": "Price Effect", "volume": "Volume Effect", "mix": "Mix Effect"}[which]
        dax = ctx.query(f'ROW("{name}", {EXPR[name]})', None, variables)
        cols, out = [name], [[vals[name]]]
        what = {"price": "from price", "volume": "from selling more or fewer units overall", "mix": "from a shift in the product mix"}[which]
        qs = [f"How much of the change in sales {ps} came {what}?",
              f"What is the {name.lower()} on sales {ps}?",
              f"Compute the {name.lower()} {ps}, at product level."]
        sort, outs = None, cols
    return record("summary", kind, ctx, qs, [f"Earlier period = {period_words(p0)[3:]}", f"Later period = {period_words(p1)[3:]}", "Compare products by name"] + DEFN + say_filters(filters),
                  outs, sort, dax, cols, out, (kind, which, p0, p1, sorted(filters)))


def pvm_price(p0, p1, filters=(), names=None): return _pvm("pvm_price", "price", p0, p1, filters, names)
def pvm_volume(p0, p1, filters=(), names=None): return _pvm("pvm_volume", "volume", p0, p1, filters, names)
def pvm_mix(p0, p1, filters=(), names=None): return _pvm("pvm_mix", "mix", p0, p1, filters, names)
def pvm_all(p0, p1, filters=(), names=None): return _pvm("pvm_all", "all", p0, p1, filters, names)


for _n in ("pvm_price", "pvm_volume", "pvm_mix", "pvm_all"):
    globals()[_n] = traced(globals()[_n])
