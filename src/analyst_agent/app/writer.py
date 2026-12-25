"""The DAX writer as a Pydantic AI agent. It is called with the exact prompt it was trained on, streams its query as it writes it,
and the query is run in Fabric. Engine errors go back to it for a corrected query; a stronger fallback model is the last resort."""
from __future__ import annotations

import asyncio
import os
import re
import sys

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from .. import executor, models
from . import dax_check, knowledge

from .. import writer_prompt as prompts  # the exact system prompt and request format the writer was trained on


def clean(text):
    """The query only: drops markdown fences and any text before DEFINE / EVALUATE."""
    text = (text or "").strip()
    m = re.search(r"```(?:dax|DAX|sql)?\s*\n(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    i = min([j for j in (text.find("DEFINE"), text.find("EVALUATE")) if j >= 0] or [0])
    return text[i:].strip()


REQUEST_KEYS = ("request", "tables", "columns", "measures", "filters", "output_columns", "sort")


# Short guidance added after the trained system prompt (the trained rules stay untouched).
GUIDANCE = ("Extra rules: use only the tables and columns given in the request, exactly as written. Never invent a column, a table or a "
            "hierarchy level (such as Date[Date].[Year]). If something seems missing, build the query from what is listed.")
USE_GUIDANCE = os.environ.get("WRITER_GUIDANCE", "on") != "off"


def system_prompt():
    return prompts.SYSTEM + ("\n\n" + GUIDANCE if USE_GUIDANCE else "")


def _agent(chat, label):
    model = OpenAIChatModel(chat.model, provider=OpenAIProvider(base_url=chat.base_url, api_key=chat.api_key or "x"))
    return Agent(model, system_prompt=system_prompt(), output_type=str, model_settings={"temperature": 0, "max_tokens": 1500}, name=label)


SKILL_DIR = knowledge.KNOW / "writer_skill"


def skill_mode():
    """WRITER_MODE=skill: a general model writes the DAX from the skill files instead of the fine-tuned adapter."""
    return os.environ.get("WRITER_MODE", "finetuned").strip().lower() == "skill"


def skill_chat():
    """The skill writer's model: WRITER_SKILL_MODEL (and _BASE_URL / _API_KEY) if set, otherwise the analyst's own model."""
    model = os.environ.get("WRITER_SKILL_MODEL") or os.environ.get("ANALYST_MODEL", "")
    if not model:
        raise models.ChatError("Set ANALYST_MODEL (or WRITER_SKILL_MODEL) in .env to use WRITER_MODE=skill.")
    a_base, a_key = models.analyst_endpoint()
    base = os.environ.get("WRITER_SKILL_BASE_URL") or a_base
    key = os.environ.get("WRITER_SKILL_API_KEY") or a_key or "x"
    return models.Chat(model, base, key)


def references():
    return sorted(p.stem for p in (SKILL_DIR / "references").glob("*.md"))


def read_reference(name):
    path = SKILL_DIR / "references" / f"{name}.md"
    if name not in references():
        return "Unknown reference. Available: " + ", ".join(references())
    return path.read_text()


def _skill_agent(chat):
    """A general model with the DAX-writing skill: its instructions, and a tool that opens one reference file at a time."""
    text = (SKILL_DIR / "SKILL.md").read_text().split("---", 2)[-1].strip()
    model = OpenAIChatModel(chat.model, provider=OpenAIProvider(base_url=chat.base_url, api_key=chat.api_key or "x"))
    agent = Agent(model, system_prompt=text, output_type=str, model_settings={"temperature": 0, "max_tokens": 4000}, name="writer")

    @agent.tool_plain(name="read_reference")
    def _open_reference(name: str) -> str:
        """Open one reference file of worked DAX examples by name (see the table in the instructions)."""
        return read_reference(name)
    return agent


def writers():
    """(label, agent) in the order they are tried: the writer (fine-tuned adapter, or the skill writer), then the optional fallback."""
    out = [("writer", _skill_agent(skill_chat()) if skill_mode() else _agent(models.writer_chat(), "writer"))]
    fb = models.fallback_writer_chat()
    if fb:
        out.append(("fallback", _agent(fb, "fallback")))
    return out


async def _generate(agent, prompt, history, deps, name, attempt, label):
    """One model call, streamed: every chunk of the query is sent to the UI as it is produced."""
    deps.send(type="writer_start", name=name, attempt=attempt, writer=label)
    text = ""
    async with agent.run_stream(prompt, message_history=history) as run:
        async for chunk in run.stream_text(delta=True):
            text += chunk
            deps.send(type="writer_delta", name=name, attempt=attempt, text=chunk)
        output = await run.get_output()
        return clean(output), run.new_messages()


def _retry(request, dax, err):
    """Engine-error retry: restate the request so the small model stays in its trained format."""
    return (prompts.request_text(request) + "\n\nYour previous query failed in the engine:\n" + dax + "\n\nError:\n" + err[:500] +
            "\n\nReturn a corrected query only, in the same style (keep the DEFINE MEASURE block for every measure you use). "
            "Use only the columns listed in the request.")


async def write_and_run(deps, name, handoff):
    request = {k: handoff[k] for k in REQUEST_KEYS if k in handoff}
    dataset = knowledge.DOMAINS[deps.domain].dataset
    attempts, history, prompt = [], None, prompts.request_text(request)
    for label, agent in writers():
        budget = 1 + (deps.max_retries if label == "writer" else 0)
        if label == "fallback":
            history, prompt = None, prompts.request_text(request)
        for _ in range(budget):
            n = len(attempts) + 1
            try:
                dax, history = await _generate(agent, prompt, history, deps, name, n, label)
            except Exception as e:  # the model endpoint failed (tunnel down, timeout...)
                attempts.append({"writer": label, "dax": "", "error": f"model call failed: {e}"})
                deps.send(type="attempt", name=name, attempt=n, writer=label, status="error", error=f"model call failed: {str(e)[:200]}", rows=0, dax="")
                break
            deps.send(type="writer_dax", name=name, attempt=n, dax=dax)
            invented = dax_check.invented_refs(dax, deps.domain)
            if invented:   # certain to fail: say so now instead of spending an engine round trip
                err = dax_check.message(invented, request)
                attempts.append({"writer": label, "dax": dax, "error": err})
                deps.send(type="attempt", name=name, attempt=n, writer=label, status="error", error="Checked before running: " + err[:500], rows=0, dax=dax)
                prompt = _retry(request, dax, err)
                continue
            try:
                table = await asyncio.to_thread(executor.run, dax, executor.MAX_ROWS, dataset)
            except executor.QueryError as e:
                err = str(e)
                attempts.append({"writer": label, "dax": dax, "error": err})
                deps.send(type="attempt", name=name, attempt=n, writer=label, status="error", error=err[:500], rows=0, dax=dax)
                prompt = _retry(request, dax, err)
                continue
            if not table["rows"]:
                attempts.append({"writer": label, "dax": dax, "error": "empty result"})
                deps.send(type="attempt", name=name, attempt=n, writer=label, status="empty", error="returned no rows", rows=0, dax=dax)
                # No rows is almost always a wrong filter in the handoff, not a writer slip; retrying makes the small
                # model drift (it dropped its DEFINE and invented columns). Hand it back to the analyst instead.
                return {"status": "error", "dax": dax, "columns": [], "rows": [], "writer": None, "attempts": attempts,
                        "error": "The query ran correctly but returned no rows. The filter values in the handoff probably do not exist "
                                 "or do not match how the tables join. Check them with find_values / the schema notes, or drop the filter."}
            attempts.append({"writer": label, "dax": dax, "error": None})
            deps.send(type="attempt", name=name, attempt=n, writer=label, status="ok", error=None, rows=len(table["rows"]), dax=dax)
            return {"status": "ok", "dax": dax, "columns": table["columns"], "rows": table["rows"], "writer": label, "attempts": attempts}
    last = attempts[-1] if attempts else {}
    return {"status": "error", "dax": last.get("dax", ""), "columns": [], "rows": [], "writer": None, "attempts": attempts,
            "error": last.get("error", "no attempt was made")}
