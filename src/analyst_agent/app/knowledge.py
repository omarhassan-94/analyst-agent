"""Domain registry and the knowledge base on disk (knowledge/shared, knowledge/domains/<name>).

Knowledge is loaded progressively: the agent sees a short index and reads files on demand. Reads are limited to the shared
files and the active domain, so one domain's definitions never leak into another's answers."""
from __future__ import annotations

import datetime
import json
import pathlib
import re
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parents[3]
KNOW = ROOT / "knowledge"


@dataclass(frozen=True)
class Domain:
    name: str
    title: str
    dataset: str            # key understood by executor.DATASET_KEYS
    blurb: str
    extra_columns: tuple = ()   # valid columns the schema tool does not list
    aliases: dict = field(default_factory=dict)
    coverage: tuple = ()        # (first, last) date that has sales; the date table usually runs wider


DOMAINS = {
    "adventureworks": Domain("adventureworks", "AdventureWorks Sales", "adventureworks",
                             "Bicycles and accessories sold online and through resellers, July 2017 to June 2020, fiscal years.",
                             extra_columns=("Date[MonthKey]",), coverage=("2017-07-01", "2020-06-15")),
    "contoso": Domain("contoso", "Contoso Sales", "contoso",
                      "Consumer electronics sold through stores, online, resellers and catalog, 2011 to 2013, no customers or orders.",
                      coverage=("2011-01-01", "2013-12-31")),
}
DEFAULT_DOMAIN = "adventureworks"


def split_front_matter(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip()
            if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":   # quoted YAML scalar
                try:
                    v = json.loads(v) if v[0] == '"' else v[1:-1]
                except ValueError:
                    v = v[1:-1]
            meta[k.strip()] = v
    return meta, m.group(2)


def read_file(path):
    return (KNOW / path).read_text()


def system_prompt():
    return split_front_matter(read_file("shared/analyst_system.md"))[1].strip()


def _describe(path):
    meta, _ = split_front_matter(path.read_text())
    return meta.get("description", "")


def index(domain):
    """[(relative path, description)] of everything the agent may read for this domain."""
    out = []
    for p in sorted((KNOW / "shared/skills").rglob("*.md")):
        out.append((str(p.relative_to(KNOW)), _describe(p)))
    for p in (sorted((KNOW / "domains" / domain).glob("*.md")) if domain else []):
        out.append((str(p.relative_to(KNOW)), _describe(p) or "Schema reference: every table, column, relationship, values and ranges."))
    return out


def allowed(domain, rel):
    p = (KNOW / rel).resolve()
    if KNOW.resolve() not in p.parents or p.suffix != ".md" or not p.is_file():
        return None
    parts = p.relative_to(KNOW.resolve()).parts
    if parts[0] == "shared" and parts[1:2] == ("skills",):
        return p
    if parts[0] == "domains" and len(parts) >= 3 and parts[1] == domain:
        return p
    return None


def read(domain, rel, max_chars=14000):
    p = allowed(domain, rel)
    if p is None:
        paths = ", ".join(r for r, _ in index(domain))
        return f"Cannot read '{rel}'. Readable files for {domain}: {paths}"
    text = split_front_matter(p.read_text())[1].strip()
    return text if len(text) <= max_chars else text[:max_chars] + "\n... (truncated; ask for a narrower file)"


def routing_table():
    """One block per domain for the analyst to choose from when no dataset is active yet."""
    lines = []
    for d in DOMAINS.values():
        text = split_front_matter(read_file(f"domains/{d.name}/domain.md"))[1]
        route = re.search(r"\*\*Route here when the question mentions:\*\*\s*(.+)", text)
        cant = re.search(r"## What you cannot answer.*?\n(.+)", text)
        lines.append(f"- `{d.name}` ({d.title}): {d.blurb}\n  Route here when the question mentions: {route.group(1) if route else ''}"
                     + (f"\n  Cannot answer: {cant.group(1)[:220]}" if cant else ""))
    return "\n".join(lines)


def domain_intro(domain):
    return split_front_matter(read_file(f"domains/{domain}/domain.md"))[1].strip()


def _schema_index(domain):
    return json.load(open(KNOW / "domains" / domain / "schema_index.json"))


def _tokens(s):
    return [t for t in re.split(r"[^a-z0-9]+", s.lower()) if len(t) > 1]


def search_schema(domain, query, k=8):
    toks = _tokens(query)
    scored = []
    for e in _schema_index(domain):
        hay, name = e["text"].lower(), e["name"].lower()
        score = sum((3 if t in name else 0) + hay.count(t) for t in toks if t in hay)
        if score:
            scored.append((score + (2 if e["kind"] == "table" else 0), e))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return "No match. Try other words, or read the domain's schema.md."
    return "\n".join(f"[{e['kind']}] {e['name']}: {e['text'][:230]}" for _, e in scored[:k])


def valid_columns(domain):
    cols = set()
    for e in _schema_index(domain):
        if e["kind"] == "column":
            cols.add(e["name"].replace("'", ""))
    cols |= set(DOMAINS[domain].extra_columns)
    return cols


def valid_tables(domain):
    return {e["name"] for e in _schema_index(domain) if e["kind"] == "table"}


def check_handoff_names(domain, tables, columns):
    """Problems with names the model does not have (invented columns are the writer's most common trap)."""
    vt, vc = valid_tables(domain), valid_columns(domain)
    vt_l, vc_l = {t.lower(): t for t in vt}, {c.lower(): c for c in vc}
    problems = []
    for t in tables:
        if t.replace("'", "") not in vt:
            hint = vt_l.get(t.lower().replace("'", ""))
            problems.append(f"table '{t}' does not exist" + (f" (did you mean '{hint}'?)" if hint else ""))
    for c in columns:
        key = c.replace("'", "")
        if key not in vc:
            hint = vc_l.get(key.lower())
            if not hint:
                col = key.split("[")[-1].rstrip("]").lower()
                near = sorted(x for x in vc if x.split("[")[-1].rstrip("]").lower() == col)
                hint = near[0] if near else None
            problems.append(f"column '{c}' does not exist" + (f" (did you mean '{hint}'?)" if hint else ""))
    return problems


# ---- typed columns and conditions -------------------------------------------------------------------------------

_TYPES = ("Integer", "Decimal", "Currency", "Double", "DateTime", "Text", "Boolean")


def column_info(domain, ref):
    """{'type','values','lo','hi','distinct'} for 'Table[Column]', parsed from the generated schema index (None if unknown)."""
    ref = ref.replace("'", "")
    for e in _schema_index(domain):
        if e["kind"] != "column" or e["name"].replace("'", "") != ref:
            continue
        t = e["text"]
        m = re.search(r"\b(%s)\b;" % "|".join(_TYPES), t)
        info = {"type": m.group(1) if m else None, "values": None, "lo": None, "hi": None, "text": t}
        v = re.search(r"values: (.*?)(?:; hierarchy|$)", t)
        if v:
            info["values"] = v.group(1)
        r = re.search(r"range (.+?) to (.+?)(?:;|$)", t)
        if r:
            info["lo"], info["hi"] = r.group(1).strip(), r.group(2).strip()
        return info
    return None


def _num(s):
    return float(str(s).replace(",", ""))


def _date(s):
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def date_columns(domain):
    out = []
    for e in _schema_index(domain):
        if e["kind"] == "column":
            i = column_info(domain, e["name"])
            if i and i["type"] == "DateTime" and i["lo"]:
                out.append(f"{e['name']} ({_date(i['lo'])} to {_date(i['hi'])})")
            elif i and i["type"] == "Integer" and re.search(r"(DateKey|MonthKey)$", e["name"]) and i["lo"]:
                out.append(f"{e['name']} (integer yyyymmdd-style key, {i['lo']} to {i['hi']})")
    return out


def check_conditions(domain, conditions):
    """Validate typed conditions against the schema. Returns (problems, filter_strings)."""
    problems, rendered = [], []
    vc = valid_columns(domain)
    for c in conditions:
        n_before = len(problems)
        col, op, vals = c.column.replace("'", ""), c.op, [str(v).strip() for v in c.values]
        if col not in vc:
            problems.append(f"filter column '{c.column}' does not exist")
            continue
        info = column_info(domain, col)
        typ = info["type"] if info else None
        if op == "between" and len(vals) != 2:
            problems.append(f"{col}: 'between' needs exactly two values"); continue
        if op in ("=", "!=", ">=", "<=") and len(vals) != 1:
            problems.append(f"{col}: '{op}' needs exactly one value"); continue
        if not vals:
            problems.append(f"{col}: no value given"); continue
        bad = False
        if typ in ("Integer", "Decimal", "Currency", "Double"):
            for v in vals:
                try:
                    _num(v)
                except ValueError:
                    problems.append(f"{col} is {typ}: '{v}' is not a number"); bad = True
            if not bad and info["lo"] and not info["lo"].count("/"):
                lo, hi = _num(info["lo"]), _num(info["hi"])
                nums = [_num(v) for v in vals]
                if op in ("=", "in") and all(n < lo or n > hi for n in nums) or op == "between" and (nums[1] < lo or nums[0] > hi):
                    problems.append(f"{col} only covers {info['lo']} to {info['hi']}; this filter selects nothing")
        elif typ == "DateTime":
            ds = [_date(v) for v in vals]
            if any(d is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for d, v in zip(ds, vals)):
                problems.append(f"{col} is DateTime: give dates as YYYY-MM-DD, got {vals}"); bad = True
            elif info["lo"]:
                lo, hi = _date(info["lo"]), _date(info["hi"])
                if op == "between" and (ds[1] < lo or ds[0] > hi) or op in ("=",) and not lo <= ds[0] <= hi:
                    problems.append(f"{col} only covers {lo} to {hi}; this filter selects nothing")
        elif typ == "Text" and info["values"]:
            for v in vals:
                if not re.search(r"(?<![\w])" + re.escape(v.lower()) + r"(?![\w])", info["values"].lower()):
                    problems.append(f"{col} is Text with the values {info['values'][:160]}; '{v}' is not one of them")
                    bad = True
        cov = DOMAINS[domain].coverage
        if cov and not bad and (col.endswith("[Year]") or typ == "DateTime" or col.endswith("DateKey")) and col.split("[")[0] in ("Calendar", "Date", "Sales"):
            c0, c1 = _date(cov[0]), _date(cov[1])
            try:
                if col.endswith("[Year]"):
                    yrs = [int(_num(v)) for v in vals]
                    lo_, hi_ = (yrs[0], yrs[-1]) if op == "between" else (min(yrs), max(yrs))
                    out = hi_ < c0.year or lo_ > c1.year
                elif typ == "DateTime":
                    ds2 = [_date(v) for v in vals]
                    out = (max(ds2) < c0 or min(ds2) > c1) if op in ("=", "between", "in") else False
                else:
                    out = False
                if out:
                    problems.append(f"{col}: there are no sales outside {cov[0]} to {cov[1]}; this filter selects nothing, tell the user instead of querying")
                    continue
            except (ValueError, TypeError):
                pass
        if bad or len(problems) > n_before:
            continue
        a = vals
        if op == "between":
            rendered.append(f"{col} from {a[0]} to {a[1]}" if typ == "DateTime" else f"{col} between {a[0]} and {a[1]}")
        elif op == "in":
            rendered.append(f"{col} in {', '.join(a)}")
        else:
            rendered.append(f"{col} {op} {a[0]}")
    return problems, rendered
