"""Runs DAX against the Power BI semantic model in Fabric through the Fabric IQ MCP server (read-only: a DAX query cannot change data).
Uses the saved sign-in of analyst_agent.fabric. Results come back as a Result with numeric cells converted."""
from __future__ import annotations

import re

from . import fabric

MAX_ROWS = 5000


class QueryError(RuntimeError):
    pass


def to_number(x):
    if isinstance(x, (int, float)) or x is None:
        return x
    s = str(x).strip()
    if re.fullmatch(r"-?\$?-?\d{1,3}(,\d{3})*(\.\d+)?|\(?\$\d[\d,]*(\.\d+)?\)?", s) and ("$" in s or "," in s):
        neg = s.startswith("(") or s.startswith("-")
        v = float(s.replace("$", "").replace(",", "").replace("(", "").replace(")", "").replace("-", ""))
        return -v if neg else v
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return s


DATASET_KEYS = {"adventureworks": "DATASET_ID", "contoso": "CONTOSO_DATASET_ID"}


def run(dax, max_rows=MAX_ROWS, dataset="adventureworks"):
    """Returns {"columns": [...], "rows": [[...]]}. Raises QueryError with the engine's message."""
    text = dax.strip()
    if not text.upper().startswith(("EVALUATE", "DEFINE")):
        raise QueryError("The query must start with DEFINE or EVALUATE.")
    try:
        t = fabric.run_dax(text, max_rows=max_rows, dataset_key=DATASET_KEYS[dataset])
    except Exception as e:  # the MCP client raises plain exceptions with the engine text
        raise QueryError(str(e)[:700])
    return {"columns": [c["name"] for c in t["columns"]], "rows": [[to_number(c) for c in r] for r in t["rows"]]}


def value_search(terms, dataset="adventureworks", per_term=5):
    """Looks up real member values in the model (Fabric IQ ValueSearch). Returns {term: [{table, column, value}]}."""
    try:
        return fabric.value_search(terms, DATASET_KEYS[dataset], per_term)
    except ValueError as err:
        raise QueryError(str(err))
