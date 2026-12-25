"""Generate the new question families (builders2) into data/dax_pairs/new_<name>.jsonl.

Usage: python3 datagen/generate2.py <set: train|val|test> [per_shape]
Shapes held out of training (docs/question_shapes.md) go only to the `test` set once they exist.
"""
import datetime as D, json, pathlib, random, sys
import builders2 as B2
from generate import finish, OUT, VALUES
from reference import shift

MONTHS = [y * 100 + m for y in (2017, 2018, 2019, 2020) for m in range(1, 13) if 201707 <= y * 100 + m <= 202005]
FILTER_DIMS = ["category", "color", "country", "region", "subcategory"]
ASOF_DAYS = [D.date(2018, 7, 1) + D.timedelta(i) for i in range(0, (D.date(2020, 6, 15) - D.date(2018, 7, 1)).days + 1)]


def flt(rng, choices=(0, 0, 1, 1, 2)):
    dims = rng.sample(FILTER_DIMS, rng.choice(choices))
    return [(d, rng.choice(VALUES[d])) for d in dims]


def month_period(start, length):
    a, b = B2.month_first_last(start)[0], B2.month_first_last(shift(start, length - 1))[1]
    return ("cal", a, b)


def two_periods(rng):
    """(base, later): both fiscal years or both calendar month ranges; later follows base and they do not overlap."""
    if rng.random() < 0.45:
        a, b = sorted(rng.sample([2018, 2019, 2020], 2))
        return ("fy", f"FY{a}"), ("fy", f"FY{b}")
    length = rng.choice((3, 6, 12, 12))
    start = rng.choice([m for m in MONTHS if shift(m, 2 * length - 1) <= 202005])
    return month_period(start, length), month_period(shift(start, length), length)


CATEGORIES = ["Bikes", "Accessories", "Clothing"]


def make(rng, shape):
    if shape == "retention_monthly":
        start = rng.choice(MONTHS[:-4]); end = shift(start, rng.randrange(1, 9))
        return B2.retention_monthly(start, min(end, 202005), filters=flt(rng, (0, 0, 1, 1)))
    if shape == "retention_by_country":
        start = rng.choice(MONTHS[:-3]); return B2.retention_by_country(start, min(shift(start, rng.randrange(1, 7)), 202005))
    if shape == "retention_between":
        base, later = two_periods(rng)
        return B2.retention_between(base, later, filters=flt(rng, (0, 0, 1, 1, 2)), by_country=rng.random() < 0.35)
    if shape == "lapsed_count":
        base, later = two_periods(rng); return B2.lapsed_customers(base, later, filters=flt(rng, (0, 0, 1, 1)))
    if shape == "lapsed_top":
        base, later = two_periods(rng); return B2.lapsed_customers(base, later, n=rng.choice((5, 10, 20)), filters=flt(rng, (0, 0, 1)))
    if shape == "lapsed_recent":
        return B2.lapsed_recent(rng.choice(ASOF_DAYS[200:]), rng.choice((30, 60, 90, 120, 180)), filters=flt(rng, (0, 0, 1)))
    if shape == "lapsed_by_country":
        base, later = two_periods(rng); return B2.lapsed_by_country(base, later)
    if shape == "both_count":
        base, later = two_periods(rng); return B2.bought_in_both(base, later, filters=flt(rng, (0, 0, 1, 1)))
    if shape == "both_top":
        base, later = two_periods(rng); return B2.bought_in_both(base, later, n=rng.choice((5, 10, 20)), filters=flt(rng, (0, 0, 1)))
    if shape == "both_categories":
        a, b = rng.sample(CATEGORIES, 2); return B2.bought_both_categories(a, b, rng.choice([None, None, two_periods(rng)[0]]))
    if shape == "only_category":
        return B2.bought_only_category(rng.choice(CATEGORIES), rng.choice([None, None, two_periods(rng)[0]]))
    if shape == "retention_quarterly":
        i = rng.randrange(0, 6); return B2.retention_quarterly(B2.QUARTERS[i], B2.QUARTERS[min(i + rng.randrange(1, 5), 6)], filters=flt(rng, (0, 0, 1)))
    if shape == "reactivated":
        return B2.reactivated_customers(rng.choice((60, 90, 120, 180, 270, 365)), filters=flt(rng, (0, 0, 1)))
    if shape == "every_quarter":
        return B2.bought_every_quarter(rng.choice(["FY2018", "FY2019"]), rng.choice((2, 3, 4)), filters=flt(rng, (0, 0, 1)))
    raise KeyError(shape)


SHAPES = ["retention_monthly", "retention_by_country", "retention_between", "lapsed_count", "lapsed_top", "lapsed_recent", "lapsed_by_country",
          "both_count", "both_top", "both_categories", "only_category"]
HELD = ["retention_quarterly", "reactivated", "every_quarter"]  # test set only
SEEDS = {"train": 41, "val": 42, "test": 43}
PREFIX = {"train": "train-n", "val": "val-n", "test": "bench-n"}


def main():
    name, per_shape = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40
    rng, seen, out = random.Random(SEEDS[name]), set(), []
    for shape in (HELD if name == "test" else SHAPES):
        got = 0
        for _ in range(4000):
            if got == per_shape:
                break
            r = make(rng, shape)
            if r is None or r["key"] in seen or len(r["gold_result"]["rows"]) > 60:
                continue
            seen.add(r["key"]); out.append(r); got += 1
        print(f"{shape}: {got}/{per_shape}", flush=True)
    counts = finish(random.Random(SEEDS[name]), out, PREFIX[name], OUT / f"new_{name}.jsonl", "benchmark" if name == "test" else "training")
    print(name, len(out), *counts[1].items())


if __name__ == "__main__":
    main()
