"""Rebuild the verified records with other schema names, existing-measure references and unused columns.

Reads data/dax_pairs/{train,val,test}_final.jsonl (verified, original names; made by assemble.py) and writes
train_mixed.jsonl, val_mixed.jsonl and test_renamed.jsonl. The answers carry over unchanged because only names change;
each variant is checked by mapping its DAX back to the original text.

Usage: python3 datagen/variants.py
"""
import collections, json, pathlib, random, re
import builders as B
from schemas import SCHEMAS, TABLES, COLUMNS, MEASURES

OUT = pathlib.Path(__file__).resolve().parents[2] / "data" / "dax_pairs"
QUOTED_ALWAYS = {"Date", "Product"}


def quote(table):
    return f"'{table}'" if " " in table or table in QUOTED_ALWAYS else table


def reverse(dax, names):
    """Map renamed DAX back to the original names (exact text)."""
    table_back = {v: k for k, v in names.items() if k in TABLES}
    column_back = {(names[t], names[f"{t}.{c}"]): (t, c) for t in TABLES for c in COLUMNS[t]}
    measure_back = {names["measure." + m]: m for m in MEASURES}

    def ref(m):
        table, column = m.group(2) or m.group(3), m.group(4)
        if table not in table_back:
            return m.group(0)
        if (table, column) in column_back:
            t, c = column_back[(table, column)]
            return f"{quote(t)}[{c}]"
        if column in MEASURES:  # measure names were already restored
            return f"{quote(table_back[table])}[{column}]"
        raise ValueError(f"unknown name {table}[{column}]")

    out = dax
    for new in sorted(measure_back, key=len, reverse=True):  # aliases, derived aliases and [Measure] references
        out = out.replace(new, measure_back[new])
    out = re.sub(r"('([^']+)'|\b([A-Za-z_][A-Za-z0-9_]*))\[([^\]]+)\]", ref, out)
    for new in sorted(table_back, key=len, reverse=True):  # tables used on their own, as in FILTER(Table, ...)
        spelled = f"(?:'{re.escape(new)}'|{re.escape(new)})"  # DAX also allows quotes around names that need none
        out = re.sub(r"([(,]\s*)" + spelled + r"(?=\s*[,)])", lambda m: m.group(1) + quote(table_back[new]), out)
    return out


def strip_measures(dax):
    lines = [l for l in dax.split("\n") if not l.startswith("    MEASURE ")]
    text = "\n".join(lines)
    return text.replace("DEFINE\nEVALUATE", "EVALUATE")


def used_measures(dax):
    return re.findall(r"^    MEASURE \S+\[([^\]]+)\] =", dax, re.M)


def variant(base, schema, rng, existing_share=0.4):
    names = SCHEMAS.get(schema, {})
    rebuilt = B.replay(base["call"], names)
    full = rebuilt["dax"]
    if reverse(full, names) != base["dax"] if names else full != base["dax"]:
        raise ValueError(f"{base['id']}: renamed query does not map back to the original")
    if rebuilt["gold_result"]["rows"] != base["gold_result"]["rows"]:
        raise ValueError(f"{base['id']}: answer changed")
    measures = used_measures(full)
    dax, listed = full, []
    if measures and rng.random() < existing_share:
        dax, listed = strip_measures(full), measures
    # unused columns, so the model has to choose which ones matter
    used = set(rebuilt["columns"])
    pool = [f"{names.get(t, t)}[{names.get(f'{t}.{c}', c)}]" for t in TABLES for c in COLUMNS[t]]
    pool = [c for c in pool if c not in used]
    extra = rng.sample(pool, rng.choice((0, 1, 2, 2, 3, 4)))
    columns = rebuilt["columns"] + extra
    rng.shuffle(columns)
    tables = rebuilt["tables"] + [t for t in dict.fromkeys(c.split("[")[0] for c in extra) if t not in rebuilt["tables"]]
    rng.shuffle(tables)
    request = dict(base["request"], tables=tables, columns=columns, measures=listed, filters=rebuilt["filters"],
                   output_columns=rebuilt["output_columns"], sort=rebuilt["sort"])
    return dict(base, id=base["id"], base_id=base["id"], schema=schema, existing_measures=bool(listed), request=request, dax=dax,
                verified=bool(base.get("verified")), call=None)


def convert(src, dst, schemas, seed):
    rng = random.Random(seed)
    base = [json.loads(l) for l in open(OUT / src, encoding="utf-8")]
    rows = [variant(b, rng.choice(schemas), rng) for b in base]
    with open(OUT / dst, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(dst, len(rows), dict(collections.Counter(r["schema"] for r in rows)),
          "existing-measure:", sum(r["existing_measures"] for r in rows), "verified:", sum(r["verified"] for r in rows))


if __name__ == "__main__":
    convert("train_final.jsonl", "train_mixed.jsonl", ["original", "A", "B", "C"], 11)
    convert("val_final.jsonl", "val_mixed.jsonl", ["original", "A", "B", "C"], 12)
    convert("test_final.jsonl", "test_renamed.jsonl", ["D"], 13)
