"""Generate batch 2 (builders3: time gaps, distributions, run rate) into data/dax_pairs/new2_<name>.jsonl.
Usage: python3 datagen/generate3.py <train|val|test> [per_shape]   (test builds only the held-out shapes)
"""
import datetime as D, pathlib, random, sys
import builders3 as B3
from generate import finish, OUT, VALUES

FILTER_DIMS = ["category", "color", "country", "region", "subcategory", "fy"]
FIRST, LAST = D.date(2017, 7, 1), D.date(2020, 6, 15)


def flt(rng, choices=(0, 0, 1, 1, 2), avoid=()):
    dims = rng.sample([d for d in FILTER_DIMS if d not in avoid], rng.choice(choices))
    return [(d, rng.choice(VALUES[d])) for d in dims]


def end_date(rng, earliest=D.date(2018, 9, 1)):
    return earliest + D.timedelta(rng.randrange((LAST - earliest).days + 1))


def make(rng, shape):
    if shape == "ship_days":
        dim = rng.choice(["country", "region", "group", "category", "channel", "fy"]); return B3.ship_days(dim, flt(rng, (0, 0, 1), avoid=(dim,)))
    if shape == "unshipped_orders":
        dim = rng.choice(["country", "region", "group", "category", "channel"]); return B3.unshipped_orders(dim, flt(rng, (0, 0, 1), avoid=(dim, "fy")))
    if shape == "orders_per_customer":
        return B3.orders_per_customer(rng.choice((3, 4, 5)), flt(rng, (0, 0, 1, 1)))
    if shape == "price_bands":
        return B3.price_bands(*rng.choice([(100, 1000), (50, 500), (25, 500), (500, 2000), (100, 500), (200, 1500)]), flt(rng, (0, 0, 1)))
    if shape == "by_weekday":
        return B3.by_weekday(flt(rng, (0, 0, 1, 1)))
    if shape == "run_rate_top":
        dim = rng.choice(["product", "subcategory", "country", "region", "category"])
        return B3.run_rate_top(dim, rng.choice((3, 5, 10)), end_date(rng), rng.choice((7, 14, 30, 60, 90)), flt(rng, (0, 0, 1), avoid=(dim, "fy")))
    if shape == "projected_year":
        fy = rng.choice(["FY2018", "FY2019", "FY2020"]); y = int(fy[2:])
        asof = D.date(y - 1, 7, 1) + D.timedelta(rng.randrange(30, 330)); asof = min(asof, LAST)
        return B3.projected_year(fy, asof, flt(rng, (0, 0, 1, 1), avoid=("fy",)))
    if shape == "run_rate_compare":
        dim = rng.choice(["country", "region", "group", "category", "subcategory"])
        return B3.run_rate_compare(dim, end_date(rng, D.date(2018, 10, 1)), rng.choice((14, 30, 60, 90)), flt(rng, (0, 0, 1), avoid=(dim, "fy")))
    # held out
    if shape == "order_gaps":
        return B3.order_gaps(rng.random() < 0.5)
    if shape == "longest_gaps":
        return B3.longest_gaps(rng.choice((3, 5, 10)))
    if shape == "order_size_bands":
        return B3.order_size_bands(*rng.choice([(500, 2000), (200, 1000), (1000, 5000), (100, 1000)]), flt(rng, (0, 0, 1)))
    if shape == "below_prior_rate":
        return B3.below_prior_rate(end_date(rng, D.date(2018, 10, 1)), rng.choice((14, 30, 60, 90)), flt(rng, (0, 0, 1), avoid=("fy",)))
    raise KeyError(shape)


SHAPES = {"ship_days": 20, "unshipped_orders": 25, "orders_per_customer": 45, "price_bands": 45, "by_weekday": 30, "run_rate_top": 45, "projected_year": 45, "run_rate_compare": 45}
HELD = ["order_gaps", "longest_gaps", "order_size_bands", "below_prior_rate"]
SEEDS = {"train": 51, "val": 52, "test": 53}
PREFIX = {"train": "train-m", "val": "val-m", "test": "bench-m"}


def main():
    name = sys.argv[1]
    per = int(sys.argv[2]) if len(sys.argv) > 2 else None
    plan = {s: (per or 4) for s in HELD} if name == "test" else {s: (per if per else n) for s, n in SHAPES.items()}
    rng, seen, out = random.Random(SEEDS[name]), set(), []
    for shape, want in plan.items():
        got = 0
        for _ in range(4000):
            if got == want:
                break
            r = make(rng, shape)
            if r is None or r["key"] in seen or len(r["gold_result"]["rows"]) > 60:
                continue
            seen.add(r["key"]); out.append(r); got += 1
        print(f"{shape}: {got}/{want}", flush=True)
    counts = finish(random.Random(SEEDS[name]), out, PREFIX[name], OUT / f"new2_{name}.jsonl", "benchmark" if name == "test" else "training")
    print(name, len(out))


if __name__ == "__main__":
    main()
