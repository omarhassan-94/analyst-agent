"""Build the frozen benchmark (100) first, then the training and validation sets, excluding benchmark queries.

Usage: python3 datagen/generate.py
"""
import collections, datetime as D, json, pathlib, random
import builders as B
from reference import ROWS, PRODUCTS, value, group, where

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "dax_pairs"
LEVELS = ("basic", "summary", "time")
# Query shapes that only the benchmark uses, so it also measures unseen shapes.
HELD_OUT = {"bottom_n", "count_above", "series_ytd", "compare_day_vs_last_year"}

GROUP_DIMS = ["country", "region", "group", "category", "subcategory", "color", "business_type", "channel", "customer_country", "fy"]
FILTER_DIMS = ["fy", "category", "country", "channel", "color", "region", "subcategory", "business_type"]
VALUES = {d: sorted({r[d] for r in ROWS if r[d] not in ("[Not Applicable]", "NA")}) for d in FILTER_DIMS}
# Columns that are blank or "[Not Applicable]" for part of the data make "by X" questions ambiguous.
CUSTOMER_DIMS = {"customer_country", "business_type", "reseller"}
_count = collections.Counter(p["SKU"] for p in PRODUCTS)
UNIQUE_SKUS = [sku for sku in sorted(_count) if _count[sku] == 1]  # some SKUs belong to two product versions
MEASURE_KEYS = list(B.MEASURES)
FYS = ["FY2018", "FY2019", "FY2020"]
FIRST, LAST = D.date(2017, 7, 1), D.date(2020, 6, 15)


def month_end(y, m):
    return D.date(y + m // 12, m % 12 + 1, 1) - D.timedelta(1)


MONTH_ENDS = [month_end(y, m) for y in (2018, 2019, 2020) for m in range(1, 13) if month_end(y, m) <= LAST]


def filters(rng, avoid=(), choices=(0, 0, 1, 1, 1, 2)):
    dims = [d for d in FILTER_DIMS if d not in avoid]
    picked = rng.sample(dims, rng.choice(choices))
    return [(d, rng.choice(VALUES[d])) for d in picked]


def clean_dim(rng, dims, flt=()):
    return rng.choice([d for d in dims if d not in [k for k, _ in flt]])


def random_filtered(rng, dims=GROUP_DIMS):
    flt = filters(rng)
    dim = clean_dim(rng, dims, flt)
    if dim in CUSTOMER_DIMS:
        flt += [("channel", "Internet" if dim == "customer_country" else "Reseller")]
        flt = list(dict(flt).items())
    return dim, flt


def make(rng, level):
    pick = rng.choice
    if level == "basic":
        kind = rng.choices(["total", "by_dim", "top", "lookup"], [30, 40, 20, 10])[0]
        if kind == "total":
            return B.total(rng.sample(MEASURE_KEYS, pick((1, 1, 2))), filters(rng))
        if kind == "by_dim":
            dim, flt = random_filtered(rng)
            dims = [dim]
            if rng.random() < 0.25:
                other = clean_dim(rng, ["category", "country", "channel", "fy"], flt)
                if other != dim and not {dim, other} & CUSTOMER_DIMS:
                    dims.append(other)
            return B.by_dim(dims, rng.sample(MEASURE_KEYS, pick((1, 1, 2))), flt, order=pick(("dim", "value")) if len(dims) == 1 else "dim")
        if kind == "top":
            dim, flt = random_filtered(rng, ["product", "subcategory", "reseller", "region", "color"])
            return B.top_n(dim, pick(["sales", "qty", "margin", "orders"]), pick((3, 5, 10)), flt, bottom=rng.random() < 0.15)
        return B.lookup(pick(UNIQUE_SKUS), pick(("List Price", "Standard Cost", "Color", "Model", "Subcategory", "Category")))
    if level == "summary":
        kind = pick(["share", "tpg", "mavg", "mva", "margin", "above", "orders", "conc", "cohort", "repeat"])
        if kind == "share":
            dim, flt = random_filtered(rng, [d for d in GROUP_DIMS if d != "fy"])
            flt = [f for f in flt if B.DIMS[f[0]][0] != B.DIMS[dim][0]]
            if dim in CUSTOMER_DIMS:
                flt = [("channel", "Internet" if dim == "customer_country" else "Reseller")]
            return B.share(dim, pick(["sales", "qty", "margin", "orders"]), flt)
        if kind == "tpg":
            outer, inner = pick([("category", "subcategory"), ("category", "product"), ("country", "category"), ("country", "subcategory"),
                                 ("group", "country"), ("channel", "subcategory"), ("fy", "subcategory"), ("country", "product"), ("color", "subcategory")])
            flt = filters(rng, avoid=(outer, inner, "category", "color", "subcategory", "region", "country"), choices=(0, 1))
            return B.top_per_group(outer, inner, pick(["sales", "qty", "margin"]), pick((1, 2, 3)), flt)
        if kind == "mavg":
            dim, flt = random_filtered(rng, [d for d in GROUP_DIMS if d != "fy"])
            return B.monthly_avg(dim, pick(["sales", "qty", "margin", "orders"]), pick(FYS), [f for f in flt if f[0] != "fy"])
        if kind == "mva":
            return B.months_vs_average(pick(["sales", "qty", "margin", "orders"]), pick(FYS), filters(rng, avoid=("fy",), choices=(0, 1)), below=rng.random() < 0.4)
        if kind == "margin":
            dim, flt = random_filtered(rng)
            return B.margin_table(dim, flt)
        if kind == "above":
            dim, flt = random_filtered(rng)
            measure = pick(["sales", "qty", "orders", "margin"])
            vals = sorted(value(measure, v) or 0 for v in group(where(ROWS, flt), dim).values())
            if len(vals) < 3:
                return None
            raw = vals[rng.randrange(1, len(vals) - 1)]
            limit = int(float(f"{raw:.1g}")) if raw > 0 else 0
            return B.above_threshold(dim, measure, limit, flt, count=rng.random() < 0.3) if limit > 0 else None
        if kind == "orders":
            dim, flt = random_filtered(rng, ["country", "region", "channel", "category", "fy", "group"])
            return B.order_stats(dim, flt)
        if kind == "conc":
            dim, flt = random_filtered(rng, ["product", "subcategory", "reseller"])
            return B.concentration(dim, pick((50, 60, 70, 75, 80, 90)), flt)
        if kind == "cohort":
            months = [y * 100 + m for y in (2018, 2019, 2020) for m in range(1, 13) if 201807 <= y * 100 + m <= 202005]
            i = rng.randrange(len(months) - 3)
            return B.cohort(months[i], months[min(len(months) - 1, i + pick((2, 5, 8, 11)))], rng.random() < 0.5)
        return B.repeat_customers(filters(rng, choices=(0, 1, 1, 2)))
    kind = rng.choices(["compare", "series"], [70, 30])[0]
    measure = pick(["sales", "sales", "sales", "qty", "margin", "orders", "cost", "customers", "aov"])
    if kind == "compare":
        grain = pick(["day_vs_last_week", "day_vs_last_month", "day_vs_last_year", "week", "month", "quarter", "month_yoy", "fytd"])
        span = (LAST - D.date(2018, 7, 1)).days
        anchor = D.date(2018, 7, 1) + D.timedelta(rng.randrange(span))
        if grain == "week":
            anchor += D.timedelta(6 - anchor.weekday())
        elif grain == "month":
            anchor = pick(MONTH_ENDS[6:])
        elif grain == "quarter":
            anchor = pick([d for d in MONTH_ENDS[6:] if d.month % 3 == 0])
        if anchor > LAST:
            return None
        flt = filters(rng, avoid=("fy",), choices=(0, 0, 1, 1))
        dim = None
        if rng.random() < 0.3 and not grain.startswith("day"):
            dim = clean_dim(rng, ["country", "category", "channel", "region", "group"], flt)
        return B.compare(grain, anchor, measure, flt, dim)
    mode = pick(["prev_month", "prev_year", "rolling3", "rolling6", "ytd"])
    end = pick(MONTH_ENDS[6:])
    start = B.months_back(end, pick((3, 6, 9, 12))) + D.timedelta(1)
    return B.month_series(measure, max(start, FIRST), end, mode, filters(rng, avoid=("fy",), choices=(0, 0, 1)))


def build(rng, counts, seen, held_out_share=0.0, cap=0.3):
    """counts: records per level. No kind may exceed `cap` of its level; no query is used twice."""
    out = []
    for level in LEVELS:
        n, kinds, got, tries = counts[level], collections.Counter(), [], 0
        held = round(n * held_out_share)
        while len(got) < n:
            tries += 1
            if tries > 20000:
                raise SystemExit(f"Could not fill {level}: {len(got)} of {n}, {kinds}")
            r = make(rng, level)
            if r is None or r["key"] in seen or len(r["gold_result"]["rows"]) > 60:
                continue
            is_held = r["kind"] in HELD_OUT
            if is_held and (not held_out_share or sum(x["kind"] in HELD_OUT for x in got) >= held):
                continue
            if not is_held and held and len(got) - sum(x["kind"] in HELD_OUT for x in got) >= n - held:
                continue
            if kinds[r["kind"]] >= max(2, int(n * cap)):
                continue
            seen.add(r["key"])
            kinds[r["kind"]] += 1
            got.append(r)
            if len(got) % 25 == 0:
                print(f"  {level}: {len(got)}/{n}", flush=True)
        out += got
    return out


def finish(rng, rows, prefix, path, wordings):
    """wordings: slice of each record's phrasings, so benchmark and training word things differently."""
    rng.shuffle(rows)
    lines = []
    for i, r in enumerate(rows, 1):
        qs = r["questions"]
        question = rng.choice(qs[-1:] if wordings == "benchmark" else (qs[:-1] or qs))
        request = {"request": question, "tables": r["tables"], "columns": r["columns"], "measures": [], "filters": r["filters"],
                   "output_columns": r["output_columns"], "sort": r["sort"]}
        lines.append(json.dumps({"id": f"{prefix}-{i:04d}", "level": r["level"], "kind": r["kind"], "question": question, "request": request,
                                 "dax": r["dax"], "gold_result": r["gold_result"], "call": r["call"], "source": "template", "verified": False, "reviewed": False},
                                ensure_ascii=False, default=str))
    path.write_text("\n".join(lines) + "\n")
    return collections.Counter((r["level"]) for r in rows), collections.Counter(r["kind"] for r in rows)


def main():
    seen = set()
    rng = random.Random(1)
    bench = build(rng, {"basic": 34, "summary": 33, "time": 33}, seen, held_out_share=0.15, cap=0.35)
    print("benchmark", *finish(rng, bench, "bench", OUT / "test.jsonl", "benchmark"))
    rng = random.Random(2)
    pool = build(rng, {"basic": 525, "summary": 525, "time": 525}, seen, cap=0.35)
    val, train = [], []
    for level in LEVELS:
        part = [r for r in pool if r["level"] == level]
        rng.shuffle(part)
        val += part[:25]
        train += part[25:]
    print("train", *finish(rng, train, "train", OUT / "train.jsonl", "training"))
    print("val", *finish(rng, val, "val", OUT / "val.jsonl", "training"))


if __name__ == "__main__":
    main()
