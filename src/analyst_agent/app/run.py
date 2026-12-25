"""Runs one conversation turn on the Pydantic AI analyst. Used by the chat page, the CLI and the evals.

    PYTHONPATH=src .venv/bin/python -m analyst_agent.app.run "Top 5 brands by sales in 2012" --domain contoso --trace
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from dataclasses import dataclass, field

from pydantic_ai.usage import UsageLimits

from .. import models
from . import analyst as A, knowledge, memory
from .deps import Deps

_AGENT = None


def get_agent():
    global _AGENT
    if _AGENT is None:
        _AGENT = A.build()
    return _AGENT


@dataclass
class Session:
    domain: object = None   # chosen by the analyst from the conversation (or set by an eval)
    history: list = field(default_factory=list)
    results: dict = field(default_factory=dict)


async def run_turn(session, text, emit=lambda ev: None, approve=None, ask=None, max_retries=2):
    agent, model_name = get_agent()
    deps = Deps(domain=session.domain, emit=emit, approve=approve, ask=ask, max_retries=max_retries, results=session.results)
    started = time.time()
    if memory.ENABLED:
        matches = memory.similar_solved(text, domain=session.domain)
        deps.extra["hint"] = memory.hint_block(matches)
        if matches:
            deps.send(type="memory", items=[f"{m['question']} ({m['domain']})" for m in matches])
    result = await agent.run(text, deps=deps, message_history=session.history, usage_limits=UsageLimits(request_limit=45),
                             event_stream_handler=A._stream_handler)
    session.history = result.all_messages()
    session.domain, session.results = deps.domain, deps.results
    ans = result.output
    u = result.usage
    out = {"question": text, "domain": deps.domain, "answer": ans.text, "assumptions": ans.assumptions, "queries": deps.queries,
           "seconds": round(time.time() - started, 1), "analyst_model": model_name, "writer_model": models.writer_chat().model,
           "tokens": {"input": u.input_tokens, "output": u.output_tokens, "requests": u.requests}, "events": deps.events}
    with open(models.ROOT / "logs" / "agent_runs.jsonl", "a") as f:
        f.write(json.dumps(dict(out, version="pydantic-ai"), ensure_ascii=False, default=str) + "\n")
    if memory.ENABLED:
        memory.learn_async(text, deps.domain, list(deps.events), ans.text, emit=emit)
    deps.send(type="answer", text=ans.text, assumptions=ans.assumptions, seconds=out["seconds"], queries=deps.queries,
              analyst_model=model_name, writer_model=out["writer_model"], domain=deps.domain)
    return out


_LOOP = None


def _loop():
    """One long-lived event loop for every turn. The agents and their HTTP clients are cached, and a client
    is bound to the loop it first ran on, so a fresh asyncio.run() per turn broke every turn after the first."""
    global _LOOP
    if _LOOP is None:
        import threading
        _LOOP = asyncio.new_event_loop()
        threading.Thread(target=_LOOP.run_forever, daemon=True, name="agent-loop").start()
    return _LOOP


def run_turn_sync(session, text, **kw):
    return asyncio.run_coroutine_threadsafe(run_turn(session, text, **kw), _loop()).result()


def format_answer(out):
    t = out["answer"]
    if out["assumptions"]:
        t += "\n\nAssumptions:\n" + "\n".join("- " + a for a in out["assumptions"])
    return t


def _trace(ev):
    t = ev["type"]
    if t in ("writer_delta", "analyst_thinking"):
        return
    detail = {"plan": lambda: ev["plan"]["interpretation"], "handoff": lambda: f"{ev['name']} {ev['step']}",
              "attempt": lambda: f"{ev['name']} attempt {ev['attempt']} {ev['status']} {ev.get('error') or ''}"[:160],
              "query": lambda: f"{ev['name']} {ev['status']} {ev['row_count']} rows", "knowledge": lambda: f"{ev['action']} {ev['path']}",
              "python": lambda: ev["code"].strip().splitlines()[0][:80], "analyst_text": lambda: ev["text"][:120],
              "ask": lambda: ev["question"], "domain": lambda: ev["domain"]}.get(t, lambda: "")
    print(f"  [{ev['t']:>6}s] {t}: {detail()}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--domain", default=None, choices=list(knowledge.DOMAINS), help="optional; by default the analyst chooses")
    p.add_argument("--trace", action="store_true")
    p.add_argument("--no-plan-wait", action="store_true", help="approve the plan automatically")
    a = p.parse_args()
    s = Session(domain=a.domain)
    approve = None if a.no_plan_wait else (lambda plan: input(f"\nPLAN: {plan['interpretation']}\n  steps: {plan['steps']}\n  assumptions: {plan['assumptions']}\napprove? (enter = yes, or type a change) > ").strip() or None)
    out = run_turn_sync(s, a.question, emit=_trace if a.trace else (lambda ev: None), approve=approve,
                        ask=lambda q: input(f"\n{q}\n> ").strip() or None)
    print("\n" + format_answer(out))
    print(f"\n[{out['queries']} queries, {out['seconds']}s, tokens {out['tokens']}]")


if __name__ == "__main__":
    main()
