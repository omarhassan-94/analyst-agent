"""Score predictions for the free-form questions: run each DAX in Fabric, compare with the gold result in adapter/benchmark/freeform/questions.jsonl.
Usage: python adapter/scripts/freeform_score.py adapter/benchmark/predictions/freeform/<file>.jsonl [...]   (prediction rows need key/id/condition and a dax or text field)
Statuses: match, match_other_order, wrong_result, wrong_columns, error, empty."""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapter" / "benchmark" / "freeform"))
from analyst_agent import fabric

QUESTIONS = {q["id"]: q for q in map(json.loads, open(ROOT / "adapter" / "benchmark" / "freeform" / "questions.jsonl")) if not q["id"].endswith("-old")}
if (ROOT / "adapter" / "benchmark" / "freeform" / "steps.jsonl").exists():
    QUESTIONS.update({q["id"]: q for q in map(json.loads, open(ROOT / "adapter" / "benchmark" / "freeform" / "steps.jsonl"))})

def num(x):
    if x is None: return 0.0
    if isinstance(x, (int, float)): return float(x)
    s = str(x).strip().replace(",", "").replace("$", "")
    pct = s.endswith("%")
    try: v = float(s.rstrip("%"))
    except ValueError: return None
    return v / 100 if pct else v

def norm(rows):
    """Numbers become floats (blank = 0). A "[Not Applicable]" member row with a blank last value is dropped."""
    out = []
    for r in rows:
        cells = [num(c) if num(c) is not None else str(c) for c in r]
        if "[Not Applicable]" in cells and cells[-1] == 0: continue
        out.append(cells)
    return out

def same_cell(a, b):
    if isinstance(a, float) and isinstance(b, float): return abs(a - b) <= max(0.011, 1e-3 * max(abs(a), abs(b)))
    return a == b

def same_row(a, b): return len(a) == len(b) and all(same_cell(x, y) for x, y in zip(a, b))

def compare(gold, got):
    g, p = norm(gold["rows"]), norm(got["rows"])
    if gold["columns"] and got["columns"] and len(gold["columns"]) != len(got["columns"]): return "wrong_columns", f"{len(got['columns'])} columns, expected {len(gold['columns'])}"
    if len(g) == len(p) and all(same_row(a, b) for a, b in zip(g, p)): return "match", ""
    if len(g) > 300 or len(p) > 300:  # big tables: compare as a bag of rows with values rounded to 2 decimals
        key = lambda r: tuple(round(c, 2) if isinstance(c, float) else c for c in r)
        import collections
        a, b = collections.Counter(map(key, g)), collections.Counter(map(key, p))
        return ("match_other_order", "") if a == b else ("wrong_result", f"{len(p)} rows (expected {len(g)}), {sum((a - b).values())} missing, {sum((b - a).values())} extra")
    left = list(p)
    for a in g:
        hit = next((i for i, b in enumerate(left) if same_row(a, b)), None)
        if hit is None: return "wrong_result", f"{len(p)} rows (expected {len(g)})"
        left.pop(hit)
    return ("match_other_order", "") if not left else ("wrong_result", f"{len(p)} rows (expected {len(g)})")

def score(path):
    out = []
    for line in open(path):
        r = json.loads(line); qid = r["id"]; dax = (r.get("dax") or "").strip()
        res = {"key": r["key"], "id": qid, "condition": r["condition"], "dax": dax}
        if not dax: res["status"] = "empty"
        else:
            try:
                t = fabric.run_dax(dax, max_rows=50000)
                res["status"], res["note"] = compare(QUESTIONS[qid]["gold_result"], {"columns": [c["name"] for c in t["columns"]], "rows": t["rows"]})
            except Exception as e:
                res["status"], res["note"] = "error", str(e)[:300]
        print(r["key"], res["status"], res.get("note", ""), flush=True); out.append(res)
    return out

if __name__ == "__main__":
    dest = ROOT / "adapter" / "benchmark" / "results" / "freeform_scores"; dest.mkdir(parents=True, exist_ok=True)
    for p in sys.argv[1:]:
        res = score(p); (dest / pathlib.Path(p).name).write_text("".join(json.dumps(r) + "\n" for r in res))
        n = {c: sum(1 for r in res if r["condition"] == c) for c in "AB"}
        print(pathlib.Path(p).stem, {c: f"{sum(1 for r in res if r['condition'] == c and r['status'].startswith('match'))}/{n[c]}" for c in "AB"})
