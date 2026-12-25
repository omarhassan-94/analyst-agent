"""Build the benchmark prompts the Colab notebook will use.

Two conditions per benchmark record: A = instructions only, B = instructions plus three worked examples from the
training set (same kind of question; never a benchmark record).
Writes adapter/benchmark/prompts/bench_prompts.jsonl. Usage: python adapter/scripts/make_prompts.py
"""
import collections, json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import writer_prompt as prompts

PAIRS = ROOT / "data" / "dax_pairs"


def load(name):
    return [json.loads(l) for l in open(PAIRS / name, encoding="utf-8")]


def main():
    train = load("train_mixed.jsonl")
    by_kind = collections.defaultdict(list)
    by_level = collections.defaultdict(list)
    for r in train:
        by_kind[(r["kind"], r["schema"])].append(r)
        by_level[r["level"]].append(r)
    rng = random.Random(7)
    rows = []
    for name, label in (("test_final.jsonl", "original"), ("test_renamed.jsonl", "renamed")):
        for rec in load(name):
            want = ["original"] if label == "original" else ["A", "B", "C"]
            pool = [r for s in want for r in by_kind[(rec["kind"], s)]]
            rng.shuffle(pool)
            shots = pool[:3]
            if len(shots) < 3:  # rare kinds: fill with other examples of the same group
                filler = [r for r in by_level[rec["level"]] if r not in shots]
                rng.shuffle(filler)
                shots += filler[:3 - len(shots)]
            assert not any(s["dax"] == rec["dax"] for s in shots)
            for condition, examples in (("A", ()), ("B", [(s["request"], s["dax"]) for s in shots])):
                rows.append({"key": f"{label}:{rec['id']}:{condition}", "set": label, "id": rec["id"], "condition": condition,
                             "level": rec["level"], "kind": rec["kind"], "messages": prompts.messages(rec["request"], examples)})
    out = ROOT / "adapter" / "benchmark" / "prompts" / "bench_prompts.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sizes = sorted(len(json.dumps(r["messages"])) for r in rows)
    print(f"{len(rows)} prompts -> {out}; characters per prompt: median {sizes[len(sizes) // 2]}, longest {sizes[-1]}")


if __name__ == "__main__":
    main()
