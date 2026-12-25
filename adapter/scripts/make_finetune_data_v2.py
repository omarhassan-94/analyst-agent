"""Combined training set for the retrain: the old 1,500 (train_mixed) plus the new families (newall_train_mixed).
Writes data/finetune/train_v2_chat.jsonl and val_v2_chat.jsonl, and the held-out prompts adapter/benchmark/prompts/heldout_prompts.jsonl
(newall_test_original and newall_test_D; conditions A = instructions only, B = plus 3 worked examples from training).
Refuses to write if any held-out or free-form question/DAX is in training, or schema D is in training."""
import collections, json, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import writer_prompt as prompts

D = ROOT / "data" / "dax_pairs"
load = lambda n: [json.loads(l) for l in open(D / n, encoding="utf-8")]
old_bench = load("test_final.jsonl") + load("test_renamed.jsonl")
held = load("newall_test_original.jsonl") + load("newall_test_D.jsonl")
free = [json.loads(l) for l in open(ROOT / "adapter" / "benchmark" / "freeform" / "questions.jsonl")]
bad_dax = {r["dax"].strip() for r in old_bench + held}
bad_q = {r["question"].strip().lower() for r in old_bench + held}
bad_ids = {r["id"] for r in old_bench + held}
bad_q |= {str(q.get("question", "")).strip().lower() for q in free}

sets = {}
for name, files in (("train", ["train_mixed.jsonl", "newall_train_mixed.jsonl"]), ("val", ["val_mixed.jsonl", "newall_val_mixed.jsonl"])):
    rows = [r for f in files for r in load(f) if r.get("verified")]
    assert len({r["id"] for r in rows}) == len(rows), "duplicate ids"
    leak = [r["id"] for r in rows if r["dax"].strip() in bad_dax or r["question"].strip().lower() in bad_q or r["id"] in bad_ids]
    assert not leak, f"leak in {name}: {leak[:5]}"
    assert not any(r.get("schema") == "D" for r in rows), "schema D must stay benchmark-only"
    random.Random(5).shuffle(rows)
    sets[name] = rows
    with open(ROOT / "data" / "finetune" / f"{name}_v2_chat.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "kind": r["kind"], "messages": prompts.messages(r["request"]) + [{"role": "assistant", "content": r["dax"]}]}, ensure_ascii=False) + "\n")
    print(name, len(rows), dict(collections.Counter(r["level"] for r in rows)), dict(collections.Counter(str(r.get("schema")) for r in rows)))

rng, by_kind = random.Random(9), collections.defaultdict(list)
for r in sets["train"]:
    by_kind[(r["kind"], r["schema"])].append(r)
new_train = [r for r in sets["train"] if r["id"].split("-")[1] in set("mnpq") or r["id"].startswith("train-") and r["id"].split("-")[1].isalpha() and len(r["id"].split("-")[1]) == 1]
out = []
for rec in held:
    schema = rec["schema"]
    want = ["original"] if schema == "original" else ["A", "B", "C"]
    pool = [r for s in want for r in by_kind[(rec["kind"], s)]] or [r for r in new_train if r["schema"] in want]
    rng.shuffle(pool)
    shots = pool[:3]
    for cond, ex in (("A", ()), ("B", [(s["request"], s["dax"]) for s in shots])):
        out.append({"key": f"heldout_{schema}:{rec['id']}:{cond}", "set": f"heldout_{schema}", "id": rec["id"], "condition": cond, "level": rec["level"], "kind": rec["kind"],
                    "messages": prompts.messages(rec["request"], ex)})
(ROOT / "adapter" / "benchmark" / "prompts" / "heldout_prompts.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
print(len(out), "held-out prompts")
