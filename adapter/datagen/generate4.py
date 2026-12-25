"""Generate batch 3 (builders4: co-purchase, customer value) into data/dax_pairs/new3_<name>.jsonl.
Usage: python3 datagen/generate4.py <train|val|test> [per_shape]   (test builds only the held-out shapes)
"""
import datetime as D, random, sys
import builders4 as B4
from generate import finish, OUT, VALUES

FILTER_DIMS = ["category", "country", "region", "fy"]
FIRST, LAST = D.date(2017, 7, 1), D.date(2020, 6, 15)


def flt(rng, choices=(0, 0, 1), avoid=()):
    dims = rng.sample([d for d in FILTER_DIMS if d not in avoid], rng.choice(choices))
    return [(d, rng.choice(VALUES[d])) for d in dims]


def asof(rng):
    return D.date(2018, 12, 31) + D.timedelta(rng.randrange((LAST - D.date(2018, 12, 31)).days + 1))


def make(rng, shape):
    dim = rng.choice(["subcategory", "subcategory", "category"])
    if shape == "co_purchase_pairs":
        return B4.co_purchase_pairs(dim, rng.choice((3, 5, 10)), flt(rng, avoid=("category",) if dim == "category" else ()))
    if shape in ("companions", "both_share", "lift"):
        flts = flt(rng, avoid=("category",) if dim == "category" else ())
        if shape == "companions":
            return B4.companions(dim, rng.choice(VALUES[dim]), rng.choice((3, 5)), flts)
        a, b = rng.sample(VALUES[dim], 2)
        return (B4.both_share if shape == "both_share" else B4.lift)(dim, a, b, flts)
    if shape == "recency_top":
        return B4.recency_top(asof(rng), rng.choice((5, 10)), rng.random() < 0.6)
    if shape == "recency_bands":
        return B4.recency_bands(asof(rng), rng.choice([(30, 90, 180), (60, 120, 365), (90, 180, 365), (30, 60, 90)]))
    if shape == "vip_customers":
        return B4.vip_customers(rng.choice((5, 10, 20)), rng.choice((2, 3, 4)))
    if shape == "rfm_segments":
        return B4.rfm_segments(asof(rng), rng.choice((90, 180, 365)))
    raise KeyError(shape)


SHAPES = {"co_purchase_pairs": 45, "companions": 45, "both_share": 40, "recency_top": 40, "recency_bands": 40, "vip_customers": 18}
HELD = ["lift", "rfm_segments"]
SEEDS = {"train": 61, "val": 62, "test": 63}
PREFIX = {"train": "train-r", "val": "val-r", "test": "bench-r"}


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
    finish(random.Random(SEEDS[name]), out, PREFIX[name], OUT / f"new3_{name}.jsonl", "benchmark" if name == "test" else "training")
    print(name, len(out))


if __name__ == "__main__":
    main()
