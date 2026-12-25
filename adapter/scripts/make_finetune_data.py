"""Turn train_mixed / val_mixed into chat-format training files (system + request -> DAX, no examples in the prompt).
Refuses to write if anything from the benchmark leaks in. Output: data/finetune/{train,val}_chat.jsonl"""
import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent.writer_prompt import messages

D = ROOT / "data" / "dax_pairs"
load = lambda n: [json.loads(l) for l in open(D / n)]
bench = load("test_final.jsonl") + load("test_renamed.jsonl")
bench_dax = {r["dax"].strip() for r in bench}
bench_q = {r["question"].strip().lower() for r in bench}
bench_ids = {r["id"] for r in bench}

for name in ("train", "val"):
    rows = [r for r in load(f"{name}_mixed.jsonl") if r.get("verified")]
    bad = [r["id"] for r in rows if r["dax"].strip() in bench_dax or r["question"].strip().lower() in bench_q or r["id"] in bench_ids]
    assert not bad, f"benchmark leak in {name}: {bad[:5]}"
    assert not any(r.get("schema") == "D" for r in rows), "schema D must stay benchmark-only"
    with open(ROOT / "data" / "finetune" / f"{name}_chat.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "kind": r["kind"], "messages": messages(r["request"]) + [{"role": "assistant", "content": r["dax"]}]}, ensure_ascii=False) + "\n")
    print(name, len(rows), dict(collections.Counter(r["level"] for r in rows)), dict(collections.Counter(str(r.get("schema")) for r in rows)))
