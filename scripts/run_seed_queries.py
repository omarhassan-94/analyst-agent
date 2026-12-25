"""Runs the seed DAX queries through Fabric IQ MCP and saves the results (first sign-in happens here).

    PYTHONPATH=src python scripts/run_seed_queries.py [seed-24 seed-25 ...]
"""
import json, pathlib, re, sys, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from analyst_agent.fabric import MCP, ROOT, env, token  # noqa: E402

OUT = ROOT / "data" / "verification" / "seed_run.json"


def pick(schema, *words):
    for word in words:
        for name in schema.get("properties", {}):
            if word in name.lower():
                return name


def main():
    cfg = env()
    model_id = cfg.get("DATASET_ID") or input("Semantic model ID (from the browser address, after /datasets/): ").strip()
    mcp = MCP(token(cfg["FABRIC_TENANT_ID"], cfg["CLIENT_ID"]))
    mcp.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
    mcp.send("notifications/initialized", notify=True)
    tools = {t["name"]: t for t in mcp.send("tools/list")["tools"]}
    print("Connected. Tools:", ", ".join(tools))
    report = {"tools": {n: t.get("inputSchema") for n, t in tools.items()}, "results": []}
    only = sys.argv[1:]  # e.g. seed-24 seed-25; other results from the last run are kept
    if only and OUT.exists():
        report["results"] = [r for r in json.loads(OUT.read_text())["results"] if r["id"] not in only]
    OUT.parent.mkdir(parents=True, exist_ok=True)

    schema = tools["ExecuteQuery"]["inputSchema"]
    id_arg, dax_arg = pick(schema, "artifactid", "modelid", "datasetid", "id"), pick(schema, "dax", "quer")
    OUT.write_text(json.dumps(report, indent=1))
    if not id_arg or not dax_arg:
        raise SystemExit(f"Unexpected tool inputs; details saved to {OUT}")

    # Look the model up by name, so a wrong ID copied from the browser does not matter.
    found = mcp.send("tools/call", {"name": "DiscoverArtifacts", "arguments": {
        "searchQuery": "AdventureWorks", "artifactTypes": ["SemanticModel"], "maxResults": 10}})
    report["discover"] = found
    OUT.write_text(json.dumps(report, indent=1))
    text = " ".join(c.get("text", "") for c in found.get("content", []))
    print("\nSearch for the model returned:\n" + text[:1500] + "\n")
    ids = sorted(set(re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", text, re.I)))
    for candidate in [model_id] + ids:
        probe = mcp.send("tools/call", {"name": "ExecuteQuery", "arguments": {
            id_arg: candidate, dax_arg: ['EVALUATE ROW("x", COUNTROWS(Sales))']}})
        if not probe.get("isError"):
            model_id = candidate
            print("Using semantic model", model_id)
            break
    else:
        report["probe"] = probe
        OUT.write_text(json.dumps(report, indent=1))
        raise SystemExit(f"No model could be queried; details saved to {OUT}")

    for line in (ROOT / "data" / "dax_pairs" / "seed.jsonl").read_text().splitlines():
        pair = json.loads(line)
        if only and pair["id"] not in only:
            continue
        dax = pair["dax"]
        if schema["properties"][dax_arg].get("type") == "array":
            dax = [dax]
        try:
            res = mcp.send("tools/call", {"name": "ExecuteQuery", "arguments": {id_arg: model_id, dax_arg: dax}})
            status, detail = ("error" if res.get("isError") else "ok"), res
        except (RuntimeError, urllib.error.URLError) as e:
            status, detail = "error", str(e)
        print(pair["id"], status)
        report["results"].append({"id": pair["id"], "status": status, "response": detail})
        OUT.write_text(json.dumps(report, indent=1))
    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()
