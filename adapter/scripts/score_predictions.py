"""Score the DAX a model wrote: run each prediction in Fabric and compare with the expected answer.

Usage: python adapter/scripts/score_predictions.py adapter/benchmark/predictions/qwen3.5-4b.jsonl [more files]
Results: adapter/benchmark/results/scores/<file>.jsonl (one line per prediction) and adapter/benchmark/results/scores/summary.md.
Statuses: match (right answer), wrong_result (runs, different answer), error (does not run),
unmappable (renamed benchmark: uses a name that is not in the schema it was given), empty (no DAX returned).
Uses the saved Fabric sign-in; the first run on a new machine opens the sign-in link.
"""
import collections, concurrent.futures as cf, json, pathlib, re, sys, threading, time, urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapter" / "scripts"))
sys.path.insert(0, str(ROOT / "adapter" / "datagen"))
from analyst_agent import fabric
import verify_pairs as vp
import variants
from schemas import SCHEMAS, TABLES

PAIRS = ROOT / "data" / "dax_pairs"
OUT = ROOT / "adapter" / "benchmark" / "results" / "scores"
WORKERS = 3
REF = re.compile(r"('([^']+)'|\b([A-Za-z_][A-Za-z0-9_]*))\[([^\]]+)\]")


def load(name):
    return {r["id"]: r for r in map(json.loads, open(PAIRS / name, encoding="utf-8"))}


ORIGINAL, RENAMED = load("test_final.jsonl"), load("test_renamed.jsonl")


def to_original(pred, dax):
    """Return DAX in the original names that Fabric knows, or a reason it cannot be mapped."""
    if pred["set"] == "original":
        return dax, None
    names = SCHEMAS["D"]
    foreign = {m.group(2) or m.group(3) for m in REF.finditer(dax)} & set(TABLES)
    if foreign:  # a table of the original model, not of the schema the model was shown
        return None, "uses original table name " + sorted(foreign)[0]
    try:
        back = variants.reverse(dax, names)
    except ValueError as e:
        return None, str(e)
    wanted = RENAMED[pred["id"]]["request"]["measures"]
    if wanted and "MEASURE" not in back:  # the request said these measures exist: add their definitions back
        defs = [l for l in ORIGINAL[pred["id"]]["dax"].split("\n") if l.startswith("    MEASURE ")]
        back = back.replace("DEFINE\n", "DEFINE\n" + "\n".join(defs) + "\n", 1) if back.lstrip().startswith("DEFINE") \
            else "DEFINE\n" + "\n".join(defs) + "\n" + back
    return back, None


class Pool:
    def __init__(self, cfg):
        self.cfg, self.lock, self.local = cfg, threading.Lock(), threading.local()
        self.token = fabric.token(cfg["FABRIC_TENANT_ID"], cfg["CLIENT_ID"])

    def client(self, fresh=False):
        if fresh or not hasattr(self.local, "mcp"):
            with self.lock:
                if fresh:
                    self.token = fabric.token(self.cfg["FABRIC_TENANT_ID"], self.cfg["CLIENT_ID"])
                token = self.token
            mcp = fabric.MCP(token)
            mcp.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
            mcp.send("notifications/initialized", notify=True)
            self.local.mcp = mcp
        return self.local.mcp

    def run(self, dax):
        for attempt in range(10):
            try:
                return vp.run(self.client(fresh=attempt > 0 and self.fresh_needed), self.cfg, dax)
            except ValueError as e:
                wait = re.search(r"Too many requests\. Retry after (\d+)", str(e))
                if not wait:
                    raise
                time.sleep(int(wait.group(1)) + 1)  # Fabric is rate limiting: wait and ask again, never count it as a model error
            except urllib.error.HTTPError as e:
                self.fresh_needed = e.code == 401
                if e.code not in (401, 429) and e.code < 500:
                    raise ValueError(f"HTTP {e.code}")
            except (urllib.error.URLError, TimeoutError):
                self.fresh_needed = True
        raise ValueError("server unavailable or still rate limited")

    fresh_needed = False


def score_file(path, pool):
    preds = [json.loads(l) for l in open(path, encoding="utf-8")]
    cache = {}

    def one(pred):
        gold = (ORIGINAL if pred["set"] == "original" else RENAMED)[pred["id"]]
        dax = (pred.get("dax") or "").strip()
        result = {"key": pred["key"], "set": pred["set"], "id": pred["id"], "condition": pred["condition"],
                  "level": gold["level"], "kind": gold["kind"]}
        if not dax:
            return {**result, "status": "empty"}
        runnable, reason = to_original(pred, dax)
        if runnable is None:
            return {**result, "status": "unmappable", "detail": reason}
        if runnable not in cache:
            try:
                cache[runnable] = ("ok", pool.run(runnable))
            except Exception as e:
                cache[runnable] = ("error", str(e)[:300])
        kind, payload = cache[runnable]
        if kind == "error":
            return {**result, "status": "error", "detail": payload}
        return {**result, "status": "match" if vp.same(payload, gold["gold_result"]["rows"]) else "wrong_result"}

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        scored = list(ex.map(one, preds))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / pathlib.Path(path).name).write_text("".join(json.dumps(r) + "\n" for r in scored))
    return scored


def pct(rows, test):
    return f"{100 * sum(map(test, rows)) / len(rows):.0f}%" if rows else "-"


def summarize():
    lines = ["| Model file | Condition | Set | n | Runs | Correct | Simple | Summary | Time |", "|---|---|---|---|---|---|---|---|---|"]
    for f in sorted(OUT.glob("*.jsonl")):
        rows = [json.loads(l) for l in open(f)]
        for cond in sorted({r["condition"] for r in rows}):
            for s in ("original", "renamed"):
                part = [r for r in rows if r["condition"] == cond and r["set"] == s]
                if part:
                    lv = lambda name: pct([r for r in part if r["level"] == name], lambda r: r["status"] == "match")
                    lines.append(f"| {f.stem} | {cond} | {s} | {len(part)} | {pct(part, lambda r: r['status'] in ('match', 'wrong_result'))} | "
                                 f"{pct(part, lambda r: r['status'] == 'match')} | {lv('basic')} | {lv('summary')} | {lv('time')} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    files = sys.argv[1:]
    if not files:
        raise SystemExit(__doc__)
    pool = Pool(fabric.env())
    for f in files:
        scored = score_file(f, pool)
        print(f"{f}: {collections.Counter(r['status'] for r in scored)}", flush=True)
    summarize()


if __name__ == "__main__":
    main()
