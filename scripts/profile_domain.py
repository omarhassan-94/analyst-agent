"""Profile a semantic model: row counts, distinct counts, min/max, and the values of low-cardinality columns.
Writes knowledge/domains/<name>/profile.json (input to build_domain_knowledge.py).

    python scripts/profile_domain.py adventureworks
    python scripts/profile_domain.py contoso
"""
import csv
import io
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapter" / "scripts"))
from analyst_agent import fabric as f  # noqa: E402
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent.executor import to_number  # noqa: E402

DOMAINS = {
    "adventureworks": ("DATASET_ID", ROOT / "data/semantic_model/aw_schema_raw.json"),
    "contoso": ("CONTOSO_DATASET_ID", ROOT / "data/contoso/schema_raw.json"),
}
MAX_VALUES = 30


class Session:
    def __init__(self, key):
        self.cfg = f.env()
        self.key = key
        self.m = f.MCP(f.token(self.cfg["FABRIC_TENANT_ID"], self.cfg["CLIENT_ID"]))
        self.m.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
        self.m.send("notifications/initialized", notify=True)

    def table(self, dax, max_rows=200):
        r = self.m.send("tools/call", {"name": "ExecuteQuery", "arguments": {"artifactId": self.cfg[self.key], "daxQueries": [dax], "maxRows": max_rows}})
        text = " ".join(c.get("text", "") for c in r["content"] if c["type"] == "text")
        if r.get("isError"):
            raise ValueError(text[:300])
        d = json.JSONDecoder().raw_decode(text[text.find("{"):])[0]
        if isinstance(d["executionResult"], str):
            for c in r["content"]:
                if c["type"] == "resource":
                    rows = list(csv.reader(io.StringIO(c["resource"]["text"])))
                    return rows[0], rows[1:]
        t = d["executionResult"]["tables"][0]
        return [c["name"] for c in t["columns"]], t["rows"]


def q(table, col):
    return f"'{table}'[{col}]"


def main(name):
    key, schema_path = DOMAINS[name]
    schema = json.load(open(schema_path))["schema"]
    s = Session(key)
    out = {"tables": {}}
    for t in schema["Tables"]:
        tn = t["Name"]
        prof = {"rows": None, "columns": {}}
        _, rows = s.table(f'EVALUATE ROW("n", COUNTROWS({q(tn, t["Columns"][0]["Name"]).split("[")[0]}))')
        prof["rows"] = int(to_number(rows[0][0]))
        parts = []
        for i, c in enumerate(t["Columns"]):
            parts.append(f'"d{i}", DISTINCTCOUNT({q(tn, c["Name"])})')
            if c["Type"] != "Text":
                parts.append(f'"lo{i}", MIN({q(tn, c["Name"])})')
                parts.append(f'"hi{i}", MAX({q(tn, c["Name"])})')
        try:
            cols, rows = s.table("EVALUATE ROW(" + ", ".join(parts) + ")")
            got = dict(zip(cols, rows[0]))
        except Exception as e:
            print("  ", tn, "profile failed:", str(e)[:120])
            got = {}
        for i, c in enumerate(t["Columns"]):
            info = {"type": c["Type"], "distinct": int(to_number(got[f"d{i}"])) if got.get(f"d{i}") not in (None, "") else None}
            if f"lo{i}" in got:
                info["min"], info["max"] = got[f"lo{i}"], got[f"hi{i}"]
            if c["Type"] == "Text" and info["distinct"] is not None and info["distinct"] <= MAX_VALUES:
                try:
                    _, vals = s.table(f"EVALUATE ORDER BY {q(tn, c['Name'])} ASC" if False else f"EVALUATE VALUES({q(tn, c['Name'])})")
                    info["values"] = sorted({v[0] for v in vals if v[0] not in (None, "")})
                except Exception as e:
                    print("  ", tn, c["Name"], "values failed:", str(e)[:100])
            elif c["Type"] == "Text":
                try:
                    _, vals = s.table(f"EVALUATE TOPN(5, VALUES({q(tn, c['Name'])}), {q(tn, c['Name'])}, ASC)")
                    info["examples"] = [v[0] for v in vals]
                except Exception:
                    pass
            prof["columns"][c["Name"]] = info
        out["tables"][tn] = prof
        print(tn, prof["rows"], "rows", len(prof["columns"]), "columns")
    dest = ROOT / "knowledge" / "domains" / name
    dest.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(dest / "profile.json", "w"), indent=1, ensure_ascii=False)
    print("wrote", dest / "profile.json")


if __name__ == "__main__":
    main(sys.argv[1])
