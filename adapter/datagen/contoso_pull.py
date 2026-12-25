"""Pull the Contoso model's tables out of Fabric into data/contoso/raw/*.csv (the raw material for independent expected answers).
Large results come back as an embedded CSV resource, which is read here. Resumes: finished chunks are skipped.
Usage: python3 datagen/contoso_pull.py
"""
import csv, io, json, pathlib, re, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapter" / "scripts"))
from analyst_agent import fabric

RAW = ROOT / "data" / "contoso" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
CHUNK = 150_000


def connect():
    cfg = fabric.env()
    mcp = fabric.MCP(fabric.token(cfg["FABRIC_TENANT_ID"], cfg["CLIENT_ID"]))
    mcp.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
    mcp.send("notifications/initialized", notify=True)
    return mcp, cfg["CONTOSO_DATASET_ID"]


def fetch_csv(mcp, model, dax, max_rows):
    for attempt in range(8):
        try:
            res = mcp.send("tools/call", {"name": "ExecuteQuery", "arguments": {"artifactId": model, "daxQueries": [dax], "maxRows": max_rows}})
        except Exception as e:  # network hiccup or rate limit
            time.sleep(10 * (attempt + 1)); continue
        text = " ".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if "Too many requests" in text:  # rate limit: wait as told and try again
            m = re.search(r"Retry after (\d+)", text)
            time.sleep(int(m.group(1)) + 2 if m else 10 * (attempt + 1)); continue
        if res.get("isError"):  # a real error (bad DAX etc.): report it, do not retry
            raise ValueError(text[:400])
        for c in res["content"]:
            if c.get("type") == "resource":
                return c["resource"]["text"]
        # small result: rebuild a CSV from the JSON reply
        t = json.JSONDecoder().raw_decode(text[text.find("{"):])[0]["executionResult"]["tables"][0]
        buf = io.StringIO(); w = csv.writer(buf)
        w.writerow([c["name"] for c in t["columns"]]); w.writerows(t["rows"])
        return buf.getvalue()
    raise RuntimeError("gave up on: " + dax[:100])


def pull(mcp, model, name, dax, max_rows=100_000):
    out = RAW / f"{name}.csv"
    if out.exists():
        return
    text = fetch_csv(mcp, model, dax, max_rows)
    out.write_text(text, encoding="utf-8")
    print(f"{name}: {text.count(chr(10))} lines", flush=True)


def main():
    mcp, model = connect()
    for t in ["Calendar", "Channel", "Geography", "Product", "ProductCategory", "ProductSubcategory", "Promotion", "Stores"]:
        pull(mcp, model, t, f"EVALUATE '{t}'" if " " in t else f"EVALUATE {t}")
    top = 3_500_000
    for lo in range(0, top, CHUNK):
        pull(mcp, model, f"Sales_{lo // CHUNK:02d}", f"EVALUATE FILTER(Sales, Sales[SalesKey] > {lo} && Sales[SalesKey] <= {lo + CHUNK})", CHUNK + 10)
    print("done", flush=True)


if __name__ == "__main__":
    main()
