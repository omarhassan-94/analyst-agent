"""Shared memory that makes the agent better over time (one memory for all users; per-user memory is a later step).

Two stores, both plain JSONL under data/memory/ so they can be read, edited and deleted by hand:
- lessons.jsonl: short durable facts learned from mistakes ("filter X selects nothing because ..."). Fed to the analyst on every turn.
  Written (a) automatically after a turn in which a query failed and a later one worked (a model distils the pair into one sentence),
  and (b) by the analyst itself through the save_lesson tool.
- solved.jsonl: questions answered successfully, with the handoffs that worked. When a similar question comes in, the analyst gets
  those handoffs as a head start (fewer schema lookups, no repeated mistakes). Only handoffs are reused, never old numbers: data is re-queried.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid

from .. import models

DIR = models.ROOT / "data" / "memory"
LOCK = threading.Lock()
ENABLED = os.environ.get('ANALYST_MEMORY', 'on') != 'off'   # evals set it to off so tests stay blind
MAX_LESSONS_SHOWN = 12
MAX_LESSON_WORDS = 45


def _path(name):
    DIR.mkdir(parents=True, exist_ok=True)
    return DIR / name


def _read(name):
    p = _path(name)
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _write(name, rows):
    _path(name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


_STOP = {"the", "and", "for", "with", "what", "which", "who", "how", "are", "was", "were", "who", "has", "had", "have", "that", "this", "their",
         "them", "each", "one", "all", "any", "from", "than", "then", "show", "give", "list", "get", "tell", "can", "please", "most", "per", "its"}


def _stem(t):
    if t.endswith("ies") and len(t) > 4:
        return t[:-3] + "y"
    return t[:-1] if t.endswith("s") and not t.endswith("ss") and len(t) > 3 else t


def _tokens(s):
    return {_stem(t) for t in re.split(r"[^a-z0-9]+", s.lower()) if len(t) > 1 and t not in _STOP}


def _sim(a, b):
    """Jaccard overlap of the meaningful words (used to drop duplicate lessons)."""
    a, b = _tokens(a), _tokens(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def _same_question(a, b):
    """Two questions are close enough to share a head start: enough common words, and the same years and numbers."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    nums = lambda t: {x for x in t if x.isdigit() and len(x) == 4}
    if nums(ta) != nums(tb):
        return False
    inter = len(ta & tb)
    return inter / len(ta | tb) >= 0.4 and inter / min(len(ta), len(tb)) >= 0.6


# ---- lessons ----------------------------------------------------------------------------------------------------

def lessons(domain=None):
    rows = [r for r in _read("lessons.jsonl") if r.get("active", True)]
    return [r for r in rows if domain is None or r["domain"] in (domain, "all")]


def add_lesson(domain, text, source):
    """Returns the stored lesson, or None if it is empty, too long or a near duplicate."""
    text = " ".join(text.split())
    if not text or len(text.split()) > MAX_LESSON_WORDS * 2:
        return None
    with LOCK:
        rows = _read("lessons.jsonl")
        for r in rows:
            if r.get("active", True) and r["domain"] == domain and _sim(r["text"], text) > 0.6:
                return None
        row = {"id": uuid.uuid4().hex[:8], "domain": domain, "text": text, "source": source, "created": time.strftime("%Y-%m-%d %H:%M"), "active": True}
        rows.append(row)
        _write("lessons.jsonl", rows)
        return row


def delete_lesson(lesson_id):
    with LOCK:
        rows = [r for r in _read("lessons.jsonl") if r["id"] != lesson_id]
        _write("lessons.jsonl", rows)


def lessons_block(domain):
    rows = lessons(domain)
    rows = sorted(rows, key=lambda r: (r["source"] == "analyst", r["created"]), reverse=True)[:MAX_LESSONS_SHOWN]
    if not rows:
        return ""
    return ("## Lessons from earlier work (learned from real mistakes; follow them)\n" + "\n".join(f"- {r['text']}" for r in rows))


# ---- solved questions -------------------------------------------------------------------------------------------

def solved():
    return _read("solved.jsonl")


def add_solved(question, domain, handoffs, answer):
    key = " ".join(sorted(_tokens(question)))
    with LOCK:
        rows = [r for r in _read("solved.jsonl") if " ".join(sorted(_tokens(r["question"]))) != key]
        rows.append({"id": uuid.uuid4().hex[:8], "question": question, "domain": domain, "handoffs": handoffs,
                     "answer_start": answer[:300], "created": time.strftime("%Y-%m-%d %H:%M")})
        _write("solved.jsonl", rows[-300:])


def similar_solved(question, domain=None, k=2):
    rows = [r for r in solved() if domain in (None, r["domain"]) and _same_question(question, r["question"])]
    return rows[-k:][::-1]


def hint_block(matches):
    if not matches:
        return ""
    out = ["## Similar questions answered before (head start; the data is always re-queried)"]
    for r in matches:
        out.append(f"- Earlier question ({r['domain']}): \"{r['question']}\". Handoffs that ran cleanly:")
        for h in r["handoffs"]:
            out.append("  " + json.dumps(h, ensure_ascii=False))
    out.append("Reuse a handoff as-is when it fits the new question; adapt only what differs (period, member, measure).")
    return "\n".join(out)


# ---- learning after a turn --------------------------------------------------------------------------------------

def _pairs(events):
    """(failed, fixed) handoff pairs from one turn: a query that failed or came back empty, then a later one that worked."""
    handoffs = {e["name"]: e["handoff"] for e in events if e["type"] == "handoff"}
    queries = [e for e in events if e["type"] == "query"]
    attempts = {}
    for e in events:
        if e["type"] == "attempt" and e["status"] != "ok":
            attempts.setdefault(e["name"], []).append(e)
    pairs = []
    for i, q in enumerate(queries):
        if q["status"] == "ok":
            continue
        later = [x for x in queries[i + 1:] if x["status"] == "ok"]
        if later and q["name"] in handoffs:
            err = (attempts.get(q["name"]) or [{}])[-1]
            pairs.append({"failed": handoffs[q["name"]], "error": str(q.get("error") or err.get("error") or "")[:400],
                          "bad_dax": (err.get("dax") or "")[:500], "fixed": handoffs[later[0]["name"]]})
    return pairs


DISTILL_PROMPT = (
    "You maintain a notebook of lessons for a business-analytics agent that briefs a small DAX-writing model. Below, one handoff failed "
    "and a later one worked. Write ONE lesson, at most 40 words, as an instruction to the analyst.\n"
    "Rules: (1) Describe what DID work versus what did not, using the exact table/column names from the two handoffs. "
    "(2) Do NOT explain why it failed unless the dataset notes below or the error text say so; never guess a cause, never claim a value or "
    "column does not exist unless the error says so. (3) No history, no apology, no DAX syntax. "
    "(4) If the pair shows no general rule (a typo, a transient error, a one-off), answer exactly NONE.\n\n")


async def _distill(pair, domain):
    from pydantic_ai import Agent
    from . import analyst as A
    model, _ = A._model()
    agent = Agent(model, output_type=str, model_settings={"temperature": 0, "max_tokens": 2500})
    from . import knowledge
    try:
        notes = knowledge.read_file(f"domains/{domain}/quirks.md")[:3500]
    except Exception:
        notes = ""
    r = await agent.run(DISTILL_PROMPT + f"Dataset notes ({domain}):\n{notes}\n\nFAILED handoff: {json.dumps(pair['failed'])}\nWhat went wrong: {pair['error']}\n"
                        f"Writer's query: {pair['bad_dax']}\nWORKED handoff: {json.dumps(pair['fixed'])}\n")
    return r.output.strip()


def learn_async(question, domain, events, answer, emit=None):
    """Runs after the answer is shown, in the background: store the solved question and distil lessons from mistakes."""
    def job():
        import asyncio
        try:
            handoffs = {e["name"]: e["handoff"] for e in events if e["type"] == "handoff"}
            ok = [handoffs[e["name"]] for e in events if e["type"] == "query" and e["status"] == "ok" and e["name"] in handoffs]
            if domain and ok and answer:
                add_solved(question, domain, ok, answer)
            for pair in _pairs(events)[:2]:
                text = asyncio.run(_distill(pair, domain))
                if text and text.upper() != "NONE":
                    row = add_lesson(domain, text, "auto")
                    if row and emit:
                        emit({"type": "learned", "lesson": row["text"], "id": row["id"]})
        except Exception as e:  # learning must never break a turn
            print("memory: learning failed:", type(e).__name__, str(e)[:200], flush=True)
    threading.Thread(target=job, daemon=True).start()
