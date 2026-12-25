"""Builds knowledge/domains/<name>/schema.md and schema_index.json from the Fabric schema dump, profile.json and table_notes.json.
    python scripts/build_domain_knowledge.py adventureworks contoso
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = {"adventureworks": ROOT / "data/semantic_model/aw_schema_raw.json", "contoso": ROOT / "data/contoso/schema_raw.json"}
TITLE = {"adventureworks": "AdventureWorks Sales", "contoso": "Contoso Sales"}


def rel_lines(schema):
    out = []
    for r in schema["ActiveRelationships"]:
        both = "BidirectionalFilter" in r
        note = next(v for k, v in r.items() if k.endswith("Filter"))
        out.append((r["FK"], r["PK"], "filters both ways" if both else "one-way filter", note))
    return out


def fmt_col(c, p):
    bits = [c["Type"]]
    if p.get("distinct") is not None:
        bits.append(f"{p['distinct']:,} distinct")
    if "min" in p:
        bits.append(f"range {p['min']} to {p['max']}")
    if p.get("values"):
        bits.append("values: " + ", ".join(str(v) for v in p["values"]))
    elif p.get("examples"):
        bits.append("e.g. " + ", ".join(repr(v) for v in p["examples"][:4]))
    if c.get("HierarchyName"):
        bits.append(f"hierarchy {c['HierarchyName']} level {c['HierarchyLevel']}")
    return "; ".join(bits)


def build(name):
    schema = json.load(open(RAW[name]))["schema"]
    prof = json.load(open(ROOT / f"knowledge/domains/{name}/profile.json"))["tables"]
    notes = json.load(open(ROOT / f"knowledge/domains/{name}/table_notes.json"))
    rels = rel_lines(schema)
    md = [f"# {TITLE[name]}: schema reference", "",
          "Generated from the live semantic model (tables, columns, relationships) and a data profile. Use these exact names in handoffs. "
          "Names with spaces or special characters are written with single quotes in DAX; the writer handles that.", "",
          "## Tables", "", "| Table | Rows | Role |", "|---|---|---|"]
    index = []
    for t in schema["Tables"]:
        tn = t["Name"]
        md.append(f"| {tn} | {prof[tn]['rows']:,} | {notes.get(tn, '').split('.')[0]} |")
    md += ["", "## Relationships (many side -> one side)", ""]
    for fk, pk, kind, note in rels:
        md.append(f"- {fk} -> {pk}  ({kind}: {note})")
        index.append({"kind": "relationship", "name": f"{fk} -> {pk}", "text": f"{fk} -> {pk} {kind} {note}"})
    measures = [(t["Name"], m) for t in schema["Tables"] for m in t.get("Measures", [])]
    md += ["", "## Saved measures", ""]
    if measures:
        for tn, m in measures:
            md.append(f"- {tn}[{m['Name']}] ({m['Type']})")
        md.append("")
        md.append("There are no other saved measures: totals such as total sales, cost, margin and counts are not in the model, so the writer defines them inside the query. Do not list them under `measures` in a handoff.")
    else:
        md.append("None. Every total (sales, cost, margin, counts) is calculated inside the query by the writer. Leave `measures` empty in handoffs.")
    for t in schema["Tables"]:
        tn = t["Name"]
        md += ["", f"## {tn}", "", notes.get(tn, ""), ""]
        index.append({"kind": "table", "name": tn, "text": f"{tn} {notes.get(tn, '')}"})
        for c in t["Columns"]:
            line = fmt_col(c, prof[tn]["columns"][c["Name"]])
            md.append(f"- `{tn}[{c['Name']}]`: {line}")
            index.append({"kind": "column", "name": f"{tn}[{c['Name']}]", "text": f"{tn} {c['Name']} {line}"})
    dest = ROOT / "knowledge/domains" / name
    (dest / "schema.md").write_text("\n".join(md) + "\n")
    json.dump(index, open(dest / "schema_index.json", "w"), indent=0, ensure_ascii=False)
    print(name, len("\n".join(md)), "chars,", len(index), "index entries")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        build(n)
