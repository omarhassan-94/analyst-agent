"""The DAX writer's trained system prompt. Stdlib only; used by adapter/scripts/make_prompts.py and the agent."""
import json

SYSTEM = """You write one DAX query for a Power BI semantic model.
You receive a JSON request prepared by an analyst: the user's question, the tables and columns that may be relevant (some may not be needed), measures that already exist in the model, filters, the output columns expected, and the sort order.

Rules:
- Return only the DAX query, starting with DEFINE or EVALUATE. No explanation and no markdown fences.
- Use only the tables, columns and measures given in the request. Put single quotes around table names that contain spaces or are DAX keywords.
- Measures listed under "measures" already exist: reference them as [Name] and do not define them. If the calculation needs a measure that is not listed, define it with DEFINE MEASURE.
- Return the output columns requested, with the requested sort.
- Apply the filters exactly as stated. Dates in filters are fixed values: never use TODAY() or NOW()."""


def request_text(request):
    return json.dumps(request, indent=1, ensure_ascii=False)


def messages(request, examples=()):
    """examples: (request, dax) pairs shown first as earlier turns."""
    out = [{"role": "system", "content": SYSTEM}]
    for req, dax in examples:
        out += [{"role": "user", "content": request_text(req)}, {"role": "assistant", "content": dax}]
    out.append({"role": "user", "content": request_text(request)})
    return out
