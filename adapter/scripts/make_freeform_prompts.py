"""Prompts for the free-form questions (adapter/benchmark/freeform/questions.jsonl). A = instructions only; B = plus 3 original-schema training examples of the
nearest template kind (a stand-in for retrieval). Writes adapter/benchmark/prompts/freeform_prompts.jsonl."""
import json, pathlib, random, sys
VARIANT = sys.argv[1] if len(sys.argv) > 1 else "v1"   # v1 = first wording, v2 = written in the trained handoff style
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import writer_prompt as prompts
NEAREST = {"free-01s": "by_dim", "free-02s": "by_dim", "free-03s": "top_n", "free-05a": "by_dim", "free-05b": "by_dim", "free-01": "top_per_group", "free-02": "cohort_retention", "free-03": "top_n", "free-04": "top_n", "free-05": "order_stats"}
train = [r for r in map(json.loads, open(ROOT / "data" / "dax_pairs" / "train_mixed.jsonl", encoding="utf-8")) if r["schema"] == "original"]
rng = random.Random(11)
rows = []
def items():
    qs = [q for q in map(json.loads, open(ROOT / "adapter" / "benchmark" / "freeform" / "questions.jsonl")) if not q["id"].endswith("-old")]
    if VARIANT != "v3": return qs
    steps = [dict(id=x["id"], handoff_v3=x["handoff"]) for x in map(json.loads, open(ROOT / "adapter" / "benchmark" / "freeform" / "steps.jsonl"))]
    q4 = [dict(q, handoff_v3=q["handoff_v2"]) for q in qs if q["id"] == "free-04"]
    return steps + q4

for q in items():
    pool = [r for r in train if r["kind"] == NEAREST[q["id"]]]; rng.shuffle(pool); shots = pool[:3]
    for cond, ex in (("A", ()), ("B", [(s["request"], s["dax"]) for s in shots])):
        rows.append({"key": f"free{VARIANT[1:] if VARIANT != 'v1' else ''}:{q['id']}:{cond}", "set": "freeform", "id": q["id"], "condition": cond, "level": "free", "kind": "free",
                     "messages": prompts.messages(q["handoff_" + VARIANT] if "handoff_" + VARIANT in q else q["handoff"], ex)})
out = ROOT / "adapter" / "benchmark" / "prompts" / ("freeform_prompts.jsonl" if VARIANT == "v1" else f"freeform_prompts_{VARIANT}.jsonl")
out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
print(len(rows), "prompts ->", out)
