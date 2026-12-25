"""Small helpers for the analyst's Python sandbox and for printing result tables."""
from __future__ import annotations

import contextlib
import io
import json

def show_table(r, limit=40):
    rows = r["rows"][:limit]
    lines = [" | ".join(r["columns"])] + [" | ".join(_fmt(c) for c in row) for row in rows]
    more = f"\n... {len(r['rows']) - limit} more rows (all {len(r['rows'])} are in the variable)" if len(r["rows"]) > limit else ""
    return "\n".join(lines) + more + f"\n({len(r['rows'])} rows)"


def _fmt(c):
    return f"{c:,.4f}".rstrip("0").rstrip(".") if isinstance(c, float) else str(c)


def run_python(code, variables, max_chars=3000):
    """Runs the analyst's code with only the standard library and the result variables. Returns printed text or the error."""
    import collections, datetime, itertools, math, statistics
    import builtins
    safe = {k: v for k, v in vars(builtins).items() if k not in ("open", "exec", "eval", "__import__", "input", "compile", "breakpoint")}
    scope = {"__builtins__": safe, "collections": collections, "datetime": datetime, "itertools": itertools, "math": math, "statistics": statistics, "json": json}
    scope.update(variables)
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            exec(compile(code, "<analyst>", "exec"), scope)
    except Exception as e:
        return f"{out.getvalue()[-max_chars:]}\nPython error: {type(e).__name__}: {e}"
    variables.update({k: v for k, v in scope.items() if k not in ("collections", "datetime", "itertools", "math", "statistics", "json", "__builtins__")})
    text = out.getvalue()
    return (text[-max_chars:] if text else "(no output; use print)")
