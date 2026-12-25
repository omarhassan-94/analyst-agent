"""Score DAX a model wrote for the Contoso benchmark. Usage: python adapter/scripts/contoso_score.py adapter/benchmark/predictions/contoso/<file>.jsonl [more]
Results: adapter/benchmark/results/contoso_scores/<file>.jsonl and summary.md. Statuses: match, wrong_result, error, empty."""
import collections, concurrent.futures as cf, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "adapter" / "scripts")); sys.path.insert(0, str(ROOT / "adapter" / "datagen"))
import contoso_verify as cv, contoso_pull as pull

OUT = ROOT / "adapter" / "benchmark" / "results" / "contoso_scores"
BENCH = {r["id"]: r for r in map(json.loads, open(ROOT / "data" / "contoso" / "bench.jsonl"))}
local = __import__("threading").local()


def score(p):
    dax = (p.get("dax") or "").strip()
    rec = BENCH[p["id"]]
    base = {"key": p["key"], "id": p["id"], "condition": p["condition"], "level": rec["level"], "kind": rec["kind"]}
    if not dax:
        return {**base, "status": "empty", "detail": ""}
    if not hasattr(local, "mcp"):
        local.mcp, local.model = pull.connect()
    try:
        _, rows = cv.parse(pull.fetch_csv(local.mcp, local.model, dax, 1000))
    except Exception as e:
        return {**base, "status": "error", "detail": str(e)[:300]}
    ok = cv.same(rows, rec["gold_result"]["rows"])
    return {**base, "status": "match" if ok else "wrong_result", "detail": "" if ok else f"got {rows[:2]} ({len(rows)} rows)"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for path in sys.argv[1:]:
        preds = [json.loads(l) for l in open(path, encoding="utf-8")]
        with cf.ThreadPoolExecutor(3) as ex:
            res = list(ex.map(score, preds))
        (OUT / pathlib.Path(path).name).write_text("".join(json.dumps(r) + "\n" for r in res))
        print(path, collections.Counter((r["condition"], r["status"]) for r in res), flush=True)
    # summary of every scored file
    lines = ["| Model file | Condition | n | Runs | Correct | Basic | Summary | Time |", "|---|---|---|---|---|---|---|---|"]
    for f in sorted(OUT.glob("*.jsonl")):
        rs = [json.loads(l) for l in open(f)]
        for c in "AB":
            sub = [r for r in rs if r["condition"] == c]
            if not sub: continue
            pct = lambda xs, k: f"{100 * sum(r['status'] == k for r in xs) / len(xs):.0f}%" if xs else "-"
            lv = lambda L: pct([r for r in sub if r["level"] == L], "match")
            runs = f"{100 * sum(r['status'] in ('match', 'wrong_result') for r in sub) / len(sub):.0f}%"
            lines.append(f"| {f.stem} | {c} | {len(sub)} | {runs} | {pct(sub, 'match')} | {lv('basic')} | {lv('summary')} | {lv('time')} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
