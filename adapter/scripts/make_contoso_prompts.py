"""Prompts for the Contoso benchmark. A = instructions only. B = instructions plus 3 worked examples from the AdventureWorks
training set (same kind of question where one exists, else same level): a different model than the one asked about, like a retrieval step would give.
Writes adapter/benchmark/prompts/contoso_prompts.jsonl."""
import collections, json, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import writer_prompt as prompts

train = [json.loads(l) for l in open(ROOT / "data" / "dax_pairs" / "train_mixed.jsonl", encoding="utf-8")]
train = [r for r in train if r["schema"] == "original"] + [r for r in train if r["schema"] != "original"][:0]
by_kind, by_level = collections.defaultdict(list), collections.defaultdict(list)
for r in train:
    by_kind[r["kind"]].append(r); by_level[r["level"]].append(r)
ALIAS = {"discount_rate": "margin_table", "return_rate": "margin_table", "compare_year_by_dim": "compare_year", "compare_quarter": "compare_quarter"}
rng = random.Random(5)
rows = []
for rec in map(json.loads, open(ROOT / "data" / "contoso" / "bench.jsonl")):
    pool = list(by_kind.get(rec["kind"]) or by_kind.get(ALIAS.get(rec["kind"], ""), []))
    rng.shuffle(pool); shots = pool[:3]
    if len(shots) < 3:
        filler = [r for r in by_level[rec["level"]] if r not in shots]; rng.shuffle(filler); shots += filler[:3 - len(shots)]
    for cond, ex in (("A", ()), ("B", [(s["request"], s["dax"]) for s in shots])):
        rows.append({"key": f"contoso:{rec['id']}:{cond}", "set": "contoso", "id": rec["id"], "condition": cond, "level": rec["level"], "kind": rec["kind"],
                     "messages": prompts.messages(rec["request"], ex)})
out = ROOT / "adapter" / "benchmark" / "prompts" / "contoso_prompts.jsonl"
out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
print(len(rows), "prompts ->", out, "| kinds with same-kind examples:", sum(1 for r in map(json.loads, open(ROOT / 'data' / 'contoso' / 'bench.jsonl')) if by_kind.get(r['kind'])), "of 99")
