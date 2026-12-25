"""Batch 4b into data/dax_pairs/new5_<name>.jsonl. Usage: python3 datagen/generate6.py <train|val|test> [per_shape]"""
import random, sys
import builders6 as B6
from generate import finish, OUT, VALUES

FILTER_DIMS = ["category", "country", "region", "fy"]
FY = [("fy", "FY2018"), ("fy", "FY2019"), ("fy", "FY2020")]


def flt(rng, choices=(0, 0, 1), avoid=()):
    dims = rng.sample([d for d in FILTER_DIMS if d not in avoid], rng.choice(choices))
    return [(d, rng.choice(VALUES[d])) for d in dims]


def make(rng, s):
    if s == "top_share": return B6.top_share(rng.choice((1, 5, 10, 20)), flt(rng, avoid=("category",)))
    if s == "products_to_share": return B6.products_to_share(rng.choice((50, 70, 80, 90)), flt(rng))
    if s == "abc_counts": return B6.abc_counts(*rng.choice([(80, 95), (70, 90), (75, 95)]), flt(rng))
    if s == "months_above_std": return B6.months_above_std(rng.choice((1, 1.5, 2)), flt(rng, avoid=("fy",)))
    if s in ("units_per_order", "items_per_order"):
        dim = rng.choice(["country", "region", "group", "category", "channel", "fy"] if s == "units_per_order" else ["channel", "country", "category", "fy"])
        return getattr(B6, s)(dim, flt(rng, (0, 0, 1), avoid=(dim,)))
    if s == "revenue_per_customer":
        dim = rng.choice(["customer_country", "category", "fy", "country"]); return B6.revenue_per_customer(dim, flt(rng, (0, 0, 1), avoid=(dim, "country") if dim == "country" else (dim,)))
    if s == "second_order_by_country": return B6.second_order_by_country()
    if s == "repeat_by_first_year": return B6.repeat_by_first_year()
    if s == "repeat_within_days": return B6.repeat_within_days(rng.choice((14, 30, 45, 60, 90, 120, 180)))
    if s == "margin_change": return B6.margin_change(rng.choice(["category", "country", "group", "region"]), *rng.sample(FY, 2))
    raise KeyError(s)


SHAPES = {"top_share": 40, "products_to_share": 40, "units_per_order": 40, "revenue_per_customer": 40, "second_order_by_country": 1, "repeat_by_first_year": 1}
HELD = ["abc_counts", "months_above_std", "items_per_order", "repeat_within_days", "margin_change"]
SEEDS = {"train": 81, "val": 82, "test": 83}
PREFIX = {"train": "train-q", "val": "val-q", "test": "bench-q"}


def main():
    name = sys.argv[1]
    per = int(sys.argv[2]) if len(sys.argv) > 2 else None
    plan = {s: (per or 4) for s in HELD} if name == "test" else {s: min(per, n) if per else n for s, n in SHAPES.items()}
    rng, seen, out = random.Random(SEEDS[name]), set(), []
    for shape, want in plan.items():
        got = 0
        for _ in range(1500):
            if got == want:
                break
            r = make(rng, shape)
            if r is None or r["key"] in seen or len(r["gold_result"]["rows"]) > 60:
                continue
            seen.add(r["key"]); out.append(r); got += 1
        print(f"{shape}: {got}/{want}", flush=True)
    finish(random.Random(SEEDS[name]), out, PREFIX[name], OUT / f"new5_{name}.jsonl", "benchmark" if name == "test" else "training")
    print(name, len(out))


if __name__ == "__main__":
    main()
