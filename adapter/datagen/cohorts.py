"""Build the cohort family: retention grid, cohort revenue, cohorts by segment, fixed return windows, repeat interval.

Writes {test,val,train}_cohort.jsonl next to the other sets; query parameters are disjoint between the three.
Usage: python3 datagen/cohorts.py
"""
import collections, json, pathlib, random
import builders as B
from generate import finish, OUT
from reference import shift, LAST_FULL_MONTH

KINDS = ["retention", "revenue", "segment", "window", "interval"]
MONTHS = [y * 100 + m for y in (2017, 2018, 2019, 2020) for m in range(1, 13) if 201708 <= y * 100 + m <= LAST_FULL_MONTH]


def pick_range(rng, longest):
    start = rng.choice(MONTHS)
    return start, shift(start, rng.randrange(longest))


def make(rng, kind):
    start, end = pick_range(rng, 4)
    if kind == "retention":
        step, top = rng.choice([(1, 3), (1, 6), (3, 9), (3, 12), (6, 12), (6, 18)])
        start, end = pick_range(rng, 4)
        return B.cohort_retention(start, end, top, step)
    if kind == "revenue":
        return B.cohort_revenue(start, end, rng.choice([None, None, 1, 3, 6, 12]))
    if kind == "segment":
        return B.cohort_segment(start, shift(start, rng.randrange(3)))
    if kind == "window":
        return B.cohort_window(start, end, rng.choice([60, 90, 180, 270, 365, 540]))
    return B.cohort_interval(start, end)


def build(rng, per_kind, seen):
    out = []
    for kind in KINDS:
        got = 0
        for _ in range(20000):
            if got == per_kind:
                break
            r = make(rng, kind)
            if r is None or r["key"] in seen or len(r["gold_result"]["rows"]) > 60:
                continue
            seen.add(r["key"])
            out.append(r)
            got += 1
        else:
            raise SystemExit(f"could not fill {kind}: {got} of {per_kind}")
    return out


def main():
    seen = set()
    for name, per_kind, seed, prefix, wording in (("test", 4, 21, "bench-c", "benchmark"), ("val", 2, 22, "val-c", "training"),
                                                   ("train", 40, 23, "train-c", "training")):
        rows = build(random.Random(seed), per_kind, seen)
        print(name, *finish(random.Random(seed), rows, prefix, OUT / f"{name}_cohort.jsonl", wording)[1].items())


if __name__ == "__main__":
    main()
