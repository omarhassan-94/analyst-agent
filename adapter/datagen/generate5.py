"""Batch 4a: family 18 into data/dax_pairs/new4_<name>.jsonl. Usage: python3 datagen/generate5.py <train|val|test> [per_shape]"""
import datetime as D, random, sys
import builders5 as B5
from generate import finish, OUT, VALUES

PAIRS = [(("fy", "FY2018"), ("fy", "FY2019")), (("fy", "FY2019"), ("fy", "FY2020")), (("fy", "FY2018"), ("fy", "FY2020")),
         (("cal", D.date(2018, 1, 1), D.date(2018, 12, 31)), ("cal", D.date(2019, 1, 1), D.date(2019, 12, 31))),
         (("cal", D.date(2018, 1, 1), D.date(2018, 12, 31)), ("cal", D.date(2019, 1, 1), D.date(2019, 12, 31)))]


def make(rng, shape):
    p0, p1 = rng.choice(PAIRS)
    d = rng.choice(["category", "country", "region"])
    flts = [] if rng.random() < 0.4 else [(d, rng.choice(VALUES[d]))]
    return getattr(B5, shape)(p0, p1, flts)


SHAPES = {"pvm_price": 45, "pvm_volume": 45, "pvm_all": 45}
HELD = ["pvm_mix"]
SEEDS = {"train": 71, "val": 72, "test": 73}
PREFIX = {"train": "train-p", "val": "val-p", "test": "bench-p"}


def main():
    name = sys.argv[1]
    per = int(sys.argv[2]) if len(sys.argv) > 2 else None
    plan = {s: (per or 6) for s in HELD} if name == "test" else {s: (per if per else n) for s, n in SHAPES.items()}
    rng, seen, out = random.Random(SEEDS[name]), set(), []
    for shape, want in plan.items():
        got = 0
        for _ in range(600):
            if got == want:
                break
            r = make(rng, shape)
            if r is None or r["key"] in seen:
                continue
            seen.add(r["key"]); out.append(r); got += 1
        print(f"{shape}: {got}/{want}", flush=True)
    finish(random.Random(SEEDS[name]), out, PREFIX[name], OUT / f"new4_{name}.jsonl", "benchmark" if name == "test" else "training")
    print(name, len(out))


if __name__ == "__main__":
    main()
