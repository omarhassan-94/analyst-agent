"""Run the Contoso benchmark DAX through Fabric and compare with the expected answers computed in pandas.
Usage: python adapter/scripts/contoso_verify.py [data/contoso/bench.jsonl]   -> marks 'verified' in the file, writes data/verification/contoso_verify.jsonl"""
import csv, io, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapter" / "scripts")); sys.path.insert(0, str(ROOT / "adapter" / "datagen"))
from analyst_agent import fabric
import contoso_pull as pull


def cell(v):
    """text -> number when it looks like one ($1,234.5 or (5) or 12.3%), else the stripped text."""
    if v is None: return None
    if not isinstance(v, str): return float(v) if isinstance(v, (int, float)) else v
    s = v.strip()
    if s == "": return None
    t = s.replace("$", "").replace(",", "")
    neg = t.startswith("(") and t.endswith(")")
    t = t.strip("()")
    pct = t.endswith("%")
    try:
        x = float(t.rstrip("%"))
        return (-x if neg else x) / (100 if pct else 1)
    except ValueError:
        return s


def parse(text):
    rows = list(csv.reader(io.StringIO(text)))
    return rows[0], [[cell(c) for c in r] for r in rows[1:] if r]


def close(p, q):
    if p is None or q is None: return p is q or (p in (None, 0) and q in (None, 0))
    if isinstance(p, str) or isinstance(q, str): return str(p).strip().lower() == str(q).strip().lower()
    return abs(p - q) <= 1e-6 * max(1, abs(q)) or (abs(q) >= 10 and p == round(p) and q != round(q) and abs(p - q) <= 0.5)


def same(got, want):
    key = lambda r: [str(x).lower() if isinstance(x, str) else ("" if x is None else f"{round(x):020d}") for x in r]
    a, b = sorted(got, key=key), sorted(want, key=key)
    return len(a) == len(b) and all(len(x) == len(y) and all(close(p, q) for p, q in zip(x, y)) for x, y in zip(a, b))


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "contoso" / "bench.jsonl")
    recs = [json.loads(l) for l in path.read_text().splitlines()]
    mcp, model = pull.connect()
    log = []
    for r in recs:
        try:
            head, rows = parse(pull.fetch_csv(mcp, model, r["dax"], 1000))
            r["verified"] = same(rows, r["gold_result"]["rows"])
            note = "" if r["verified"] else f"got {rows[:3]} ({len(rows)} rows) want {r['gold_result']['rows'][:3]} ({len(r['gold_result']['rows'])} rows)"
        except Exception as e:
            r["verified"], note = False, "ERROR " + str(e)[:300]
        log.append({"id": r["id"], "kind": r["kind"], "ok": r["verified"], "note": note})
        print(r["id"], r["kind"], "OK" if r["verified"] else "FAIL " + note[:250], flush=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    (ROOT / "data" / "verification" / "contoso_verify.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log))
    print(sum(r["verified"] for r in recs), "of", len(recs), "verified")


if __name__ == "__main__":
    main()
