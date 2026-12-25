"""Merge the cohort family into the three sets, keeping the equal thirds.

For each set, as many non-cohort `summary` records as there are cohort records are removed (never the benchmark's
held-out kinds), then the cohort records are added. Reads verified files only.
Writes {train,val,test}_final.jsonl with original names; variants.py builds the mixed sets from these.
"""
import collections, json, pathlib, random
from generate import HELD_OUT

OUT = pathlib.Path(__file__).resolve().parents[2] / "data" / "dax_pairs"


def load(name):
    rows = [json.loads(l) for l in open(OUT / name, encoding="utf-8")]
    assert all(r.get("verified") for r in rows), f"{name} has records that are not verified"
    return rows


def main():
    for name, seed in (("test", 31), ("val", 32), ("train", 33)):
        base, cohort = load(f"{name}.jsonl"), load(f"{name}_cohort.jsonl")
        rng = random.Random(seed)
        old = [r for r in base if r["level"] == "summary" and not r["kind"].startswith("cohort") and r["kind"] not in HELD_OUT]
        drop = {r["id"] for r in rng.sample(old, len(cohort))}
        final = [r for r in base if r["id"] not in drop] + cohort
        rng.shuffle(final)
        with open(OUT / f"{name}_final.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in final)
        print(name, len(final), dict(collections.Counter(r["level"] for r in final)),
              "cohort kinds:", dict(collections.Counter(r["kind"] for r in final if r["kind"].startswith("cohort"))))


if __name__ == "__main__":
    main()
