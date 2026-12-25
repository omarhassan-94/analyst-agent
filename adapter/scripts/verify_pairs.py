"""Run generated pairs through Fabric IQ and compare each result with its independently computed answer.

Usage: python adapter/scripts/verify_pairs.py data/dax_pairs/test.jsonl [more files]
Safe to stop and rerun: records already checked are skipped. Sign-in is asked again when the token expires.
"""
import json, sys, time, urllib.error
from analyst_agent import fabric

RESULTS = fabric.ROOT / "data" / "verification"


def numbers(row):
    out = []
    for v in row:
        if v is None:
            out.append(None)
            continue
        try:
            out.append(float(v))
        except (ValueError, TypeError):
            pass  # text and date labels
    return out


def close(p, q):
    if p is None or q is None:
        return p is q
    if abs(p - q) <= 1e-6 * max(1, abs(q)):
        return True
    # The tool returns whole-number text ('4359') for columns formatted as whole numbers.
    return p == round(p) and q != round(q) and abs(p - q) <= 0.5


def same(got, want):
    order = lambda row: [(-1e18 if v is None else round(v)) for v in row]
    a, b = sorted(map(numbers, got), key=order), sorted(map(numbers, want), key=order)
    return len(a) == len(b) and all(len(x) == len(y) and all(close(p, q) for p, q in zip(x, y)) for x, y in zip(a, b))


def connect(cfg):
    mcp = fabric.MCP(fabric.token(cfg["FABRIC_TENANT_ID"], cfg["CLIENT_ID"]))
    mcp.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
    mcp.send("notifications/initialized", notify=True)
    return mcp


def run(mcp, cfg, dax):
    res = mcp.send("tools/call", {"name": "ExecuteQuery", "arguments": {
        "artifactId": cfg["DATASET_ID"], "daxQueries": [dax], "maxRows": 250}})
    text = " ".join(c.get("text", "") for c in res.get("content", []))
    if res.get("isError"):
        raise ValueError(text[:600])
    start = text.find("{")
    try:
        # The reply can carry more text after the JSON block; read only the first block.
        return json.JSONDecoder().raw_decode(text[start:])[0]["executionResult"]["tables"][0]["rows"]
    except (ValueError, KeyError, IndexError) as e:
        raise ValueError(f"unreadable reply ({e}): {text[:300]} ... {text[-300:]}")


def main():
    cfg = fabric.env()
    if len(sys.argv) < 2 or not cfg.get("DATASET_ID"):
        raise SystemExit("Give one or more .jsonl files, and set DATASET_ID in .env")
    RESULTS.mkdir(parents=True, exist_ok=True)
    mcp = connect(cfg)
    # The ID in .env may be the workspace's; a trivial query shows whether the model ID is right.
    try:
        run(mcp, cfg, 'EVALUATE ROW("x", COUNTROWS(Sales))')
    except (ValueError, KeyError, RuntimeError):
        cfg["DATASET_ID"] = input("That DATASET_ID cannot be queried. Semantic model ID: ").strip()
    for path in sys.argv[1:]:
        pairs = [json.loads(l) for l in open(path, encoding="utf-8")]
        log = RESULTS / (path.rsplit("/", 1)[-1].replace(".jsonl", "") + "_verify.jsonl")
        done = {}
        if log.exists():
            done = {r["id"]: r for r in map(json.loads, log.read_text().splitlines())}
        for p in pairs:  # expected answers may have changed since the stored reply was compared
            e = done.get(p["id"])
            if e and e["dax"] == p["dax"] and e["status"] != "error" and "rows" in e:
                e["status"] = "match" if same(e["rows"], p["gold_result"]["rows"]) else "mismatch"
        todo = [p for p in pairs if done.get(p["id"], {}).get("dax") != p["dax"] or done[p["id"]]["status"] == "error"]
        print(f"{path}: {len(todo)} to check, {len(pairs) - len(todo)} already checked")
        with log.open("a") as out:
            for n, p in enumerate(todo, 1):
                for attempt in range(5):
                    try:
                        rows = run(mcp, cfg, p["dax"])
                        status = "match" if same(rows, p["gold_result"]["rows"]) else "mismatch"
                        result = {"rows": rows[:60]}
                    except urllib.error.HTTPError as e:
                        if e.code == 401:
                            mcp = connect(cfg)
                            continue
                        if e.code == 429 or e.code >= 500:
                            wait = int(e.headers.get("Retry-After") or 20 * (attempt + 1))
                            print(f"  server busy ({e.code}), waiting {wait}s")
                            time.sleep(wait)
                            continue
                        status, result = "error", {"error": str(e)}
                    except (urllib.error.URLError, TimeoutError):
                        time.sleep(10)
                        continue
                    except (ValueError, KeyError, IndexError, RuntimeError) as e:
                        status, result = "error", {"error": str(e)[:600]}
                    break
                else:
                    print("Stopping: the server keeps refusing. Run the same command later to continue.")
                    return
                done[p["id"]] = {"id": p["id"], "status": status, "dax": p["dax"], **result}
                out.write(json.dumps(done[p["id"]]) + "\n")
                out.flush()
                if status != "match" or n % 25 == 0:
                    print(f"  {n}/{len(todo)} {p['id']} {status}")
        for p in pairs:
            p["verified"] = done.get(p["id"], {}).get("status") == "match"
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs)
        bad = [p for p in pairs if not p["verified"]]
        print(f"{path}: {len(pairs) - len(bad)} of {len(pairs)} verified; not verified by kind:",
              {k: sum(p['kind'] == k for p in bad) for k in sorted({p['kind'] for p in bad})})


if __name__ == "__main__":
    main()
