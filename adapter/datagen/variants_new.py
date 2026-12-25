"""Renamed-schema variants for the new families (batches 1 to 4). Same as variants.py but replays each record through the module that built it.

Reads data/dax_pairs/new{,2,3,4,5}_{train,val,test}.jsonl (all verified).
Writes newall_train_mixed.jsonl, newall_val_mixed.jsonl (original, A, B, C; validation rows whose DAX is in train are dropped),
newall_test_original.jsonl and newall_test_D.jsonl (held-out shapes; D is benchmark-only names).
Usage: python3 datagen/variants_new.py
"""
import collections, importlib, json, random, types
import builders2 as B2
import variants as V
from variants import OUT

PREFIXES = ["new", "new2", "new3", "new4", "new5"]


def _tuples(x):
    if isinstance(x, list) and x and all(isinstance(i, list) and len(i) == 2 and all(isinstance(j, str) for j in i) for i in x):
        return [tuple(i) for i in x]
    return x


def replay(call, names=None):
    mod = importlib.import_module(call["module"])
    args = [_tuples(B2._as_period(B2._unplain(a))) for a in call["args"]]
    kwargs = {k: _tuples(B2._as_period(B2._unplain(v))) for k, v in call["kwargs"].items()}
    rec = getattr(mod, call["fn"])(*args, **kwargs, names=names or {})
    base = CURRENT.get("rows")  # tied rows can come back in another order; keep the stored order if it is the same set of rows
    if rec and base is not None and rec["gold_result"]["rows"] != base and sorted(map(repr, rec["gold_result"]["rows"])) == sorted(map(repr, base)):
        rec["gold_result"]["rows"] = base
    return rec


CURRENT = {}
V.B = types.SimpleNamespace(replay=replay)


def load(suffix):
    rows = []
    for p in PREFIXES:
        for l in open(OUT / f"{p}_{suffix}.jsonl", encoding="utf-8"):
            r = json.loads(l)
            assert r.get("verified"), (p, r["id"])
            rows.append(r)
    return rows


def write(name, rows):
    with open(OUT / name, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(name, len(rows), dict(collections.Counter(r["schema"] for r in rows)), "existing-measure:", sum(r["existing_measures"] for r in rows))


def main():
    train, val, test = load("train"), load("val"), load("test")
    test = [r for r in test if r["kind"] != "items_per_order"]  # same DAX as units_per_order, only the wording differs: not a new shape
    seen = {r["dax"] for r in train}
    val = [r for r in val if r["dax"] not in seen]
    rng = random.Random(21)
    def var(b, schema):
        CURRENT["rows"] = b["gold_result"]["rows"]
        return V.variant(b, schema, rng)

    write("newall_train_mixed.jsonl", [var(b, rng.choice(["original", "A", "B", "C"])) for b in train])
    write("newall_val_mixed.jsonl", [var(b, rng.choice(["original", "A", "B", "C"])) for b in val])
    write("newall_test_original.jsonl", [var(b, "original") for b in test])
    write("newall_test_D.jsonl", [var(b, "D") for b in test])


if __name__ == "__main__":
    main()
