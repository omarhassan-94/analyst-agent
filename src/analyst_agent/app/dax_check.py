"""Checks a finished DAX query before it is run: every Table[Column] it touches must exist in the schema, and hierarchy levels
such as Date[Date].[Year] (never offered in a request) are refused. This catches the writer's invented columns without an engine round trip."""
from __future__ import annotations

import re

from . import knowledge

KEYWORDS = {"by", "return", "in", "and", "or", "not", "asc", "desc", "evaluate", "measure", "then", "else", "if", "var", "define", "from", "at"}
REF = re.compile(r"(?:'([^']+)'|\b([A-Za-z_]\w*))\[([^\]]+)\](\.\[[^\]]+\])?")


def _key(table, col):
    return f"{table.replace(chr(39), '').strip().lower()}[{col.strip().lower()}]"


def invented_refs(dax, domain):
    """References that cannot exist: columns missing from the schema, or hierarchy levels. Measures the query DEFINEs itself are fine."""
    valid = {c.lower() for c in knowledge.valid_columns(domain)}
    defined = {m.group(1).lower() for m in re.finditer(r"MEASURE\s+(?:'[^']+'|\w+)\[([^\]]+)\]", dax, re.I)}
    body = re.sub(r'"(?:[^"]|"")*"', '""', dax)          # string literals are not references
    bad = set()
    for m in REF.finditer(body):
        table, col, level = m.group(1) or m.group(2), m.group(3), m.group(4)
        if table.lower() in KEYWORDS or col.lower() in defined:
            continue
        if level:
            bad.add(f"{table}[{col}]{level}")
        elif _key(table, col) not in valid:
            bad.add(f"{table}[{col}]")
    return sorted(bad)


def message(bad, handoff):
    return ("The query uses columns that do not exist: " + ", ".join(bad) + ". Use only the columns given in the request, exactly as written: "
            + ", ".join(handoff.get("columns", [])) + ". Never invent a column or a hierarchy level (such as .[Year]); "
            "if something you need is missing, work with what is listed.")
