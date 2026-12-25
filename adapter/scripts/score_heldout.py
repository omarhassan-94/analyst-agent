"""Score predictions for the held-out new-shape questions (data/dax_pairs/newall_test_{original,D}.jsonl).
Renamed (schema D) answers are mapped back to the original names, then run in Fabric and compared with the gold result.
Usage: python adapter/scripts/score_heldout.py adapter/benchmark/predictions/heldout/<file>.jsonl [...]; results in adapter/benchmark/results/heldout_scores/ with a per-kind summary."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapter" / "benchmark" / "freeform")); sys.path.insert(0, str(ROOT / "adapter" / "scripts")); sys.path.insert(0, str(ROOT / "adapter" / "datagen"))
from analyst_agent import fabric
from freeform_score import compare
import variants
from schemas import SCHEMAS

REC = {}
for name in ("newall_test_original", "newall_test_D"):
    for r in map(json.loads, open(ROOT / "data" / "dax_pairs" / f"{name}.jsonl", encoding="utf-8")):
        REC[(r["schema"], r["id"])] = r

def score(path):
    out = []
    for line in open(path):
        p = json.loads(line); schema = p["set"].split("_", 1)[1]; rec = REC[(schema, p["id"])]
        dax = (p.get("dax") or "").strip(); res = {"key": p["key"], "id": p["id"], "kind": rec["kind"], "condition": p["condition"], "schema": schema}
        if not dax: res["status"] = "empty"
        else:
            try:
                if schema == "D": dax = variants.reverse(dax, SCHEMAS["D"])
                t = fabric.run_dax(dax, max_rows=50000)
                res["status"], res["note"] = compare(rec["gold_result"], {"columns": [c["name"] for c in t["columns"]], "rows": t["rows"]})
            except Exception as e:
                res["status"], res["note"] = "error", str(e)[:300]
        print(p["key"], res["status"], res.get("note", ""), flush=True); out.append(res)
    return out

if __name__ == "__main__":
    dest = ROOT / "adapter" / "benchmark" / "results" / "heldout_scores"; dest.mkdir(parents=True, exist_ok=True)
    for path in sys.argv[1:]:
        res = score(path); (dest / pathlib.Path(path).name).write_text("".join(json.dumps(r) + "\n" for r in res))
        for cond in "AB":
            rs = [r for r in res if r["condition"] == cond]
            if rs: print(pathlib.Path(path).stem, cond, f"{sum(r['status'].startswith('match') for r in rs)}/{len(rs)}", dict(collections.Counter(r["kind"] for r in rs if r["status"].startswith("match"))))
