"""The analyst as a Pydantic AI agent: typed tools for knowledge, values, plan approval, data queries and calculation."""
from __future__ import annotations

import asyncio
import json

from typing import Literal, Optional

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.messages import (FunctionToolCallEvent, PartDeltaEvent, PartStartEvent, TextPart, TextPartDelta, ThinkingPart,
                                  ThinkingPartDelta)
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from .. import executor, models
from .pytools import run_python as _run_python, show_table
from . import memory, charts, knowledge, writer
from .deps import MAX_QUERIES, Deps


class Condition(BaseModel):
    """One typed filter on a column. The system checks the column exists and the value fits the column's type and range."""
    column: str = Field(description="Table[Column], exact name from the schema, e.g. 'Calendar[Year]' or 'Product[ProductCategory]'")
    op: Literal["=", "!=", "in", "between", ">=", "<="] = Field(description="Operator. 'between' takes two values; 'in' takes several")
    values: list[str] = Field(description="Value(s) written the way the column's type needs: integers as 2012, dates as YYYY-MM-DD for DateTime "
                                         "columns, text exactly as listed in the schema (use find_values when the schema does not list the values)")


class Handoff(BaseModel):
    """The request sent to the DAX writer. Exactly the format it was trained on."""
    name: str = Field(description="Short name of this step, e.g. 'Top products FY2019'")
    request: str = Field(description="One or two plain sentences: what this step asks for. No DAX, no formulas.")
    tables: list[str] = Field(description="Tables needed, exact names from the schema reference")
    columns: list[str] = Field(description="Table[Column] the query may use. Every column used by a filter or an output must be here.")
    measures: list[str] = Field(default_factory=list, description="Saved measures that exist in the model (usually none)")
    conditions: list[Condition] = Field(default_factory=list, description="Column filters (periods, members, ranges). Prefer this for every filter on a column: it is checked against the schema before the writer sees it")
    filters: list[str] = Field(default_factory=list, description="Only for things that are not a column condition: 'Top 10', 'Exclude CustomerKey -1', definitions in words")
    output_columns: list[str] = Field(description="Result columns in order, with the exact names wanted back")
    sort: str | None = Field(default=None, description="e.g. 'Total Sales descending'")


class ChartSpec(BaseModel):
    """What to draw from a result table (r1, r2, ... or a table saved with save_table). Only retrieved data can be plotted."""
    chart: Literal["bar", "stacked_bar", "line", "area", "scatter", "pie", "heatmap", "cohort_heatmap"]
    source: str = Field(description="Name of the result table to plot, e.g. 'r1' or the name given to save_table")
    title: str = Field(description="A title that states what is shown, with the period, e.g. 'Sales by channel, 2013'")
    x: str = Field(description="Column for the x axis (categories or time). Heatmaps: the column index, e.g. 'Months Since First Order'")
    y: str = Field(description="Numeric column for the y axis. Heatmaps: the row label column, e.g. 'Cohort Month'")
    value: Optional[str] = Field(default=None, description="Heatmaps only: the numeric column shown in each cell, e.g. 'Retention Rate'")
    series: Optional[str] = Field(default=None, description="Optional column that splits the data into coloured series (line, bar, area, scatter)")
    x_title: Optional[str] = None
    y_title: Optional[str] = None
    value_title: Optional[str] = Field(default=None, description="Heatmap colour-bar title")
    value_format: Literal["number", "percent", "money"] = Field(default="number", description="'percent' expects fractions (0.25 shows 25%)")
    cohort_size: Optional[str] = Field(default=None, description="cohort_heatmap only: column with the cohort size, shown as n= in the row label")
    horizontal: bool = Field(default=False, description="bar only: horizontal bars, best for long category names")
    show_values: bool = True


class Answer(BaseModel):
    """The final reply to the user."""
    text: str = Field(description="Key numbers first, then a small markdown table if useful. Plain language.")
    assumptions: list[str] = Field(default_factory=list, description="Definitions and assumptions used, one per item, including the data window")


def _model():
    c = models.analyst_chat()
    return OpenAIChatModel(c.model, provider=OpenAIProvider(base_url=c.base_url, api_key=c.api_key)), c.model


async def _stream_handler(ctx: RunContext[Deps], events):
    """Turns the model's own narration and tool calls into UI events."""
    buf = {"text": "", "think": ""}

    def flush():
        for kind, key in (("analyst_thinking", "think"), ("analyst_text", "text")):
            if buf[key].strip():
                ctx.deps.send(type=kind, text=buf[key].strip())
            buf[key] = ""

    async for ev in events:
        if isinstance(ev, PartStartEvent):
            if isinstance(ev.part, TextPart):
                buf["text"] += ev.part.content
            elif isinstance(ev.part, ThinkingPart):
                buf["think"] += ev.part.content or ""
        elif isinstance(ev, PartDeltaEvent):
            if isinstance(ev.delta, TextPartDelta):
                buf["text"] += ev.delta.content_delta
            elif isinstance(ev.delta, ThinkingPartDelta) and ev.delta.content_delta:
                buf["think"] += ev.delta.content_delta
        elif isinstance(ev, FunctionToolCallEvent):
            flush()
    flush()


def build():
    model, model_name = _model()
    agent = Agent(model, deps_type=Deps, output_type=Answer, retries=4, name="analyst",
                  instructions=knowledge.system_prompt(), model_settings={"temperature": 0, "max_tokens": 4000})

    def need_domain(ctx):
        if not ctx.deps.domain:
            raise ModelRetry("No dataset is active yet. Decide from the question which dataset it belongs to and call switch_domain, "
                             "or ask the user which one they mean with ask_user.")

    @agent.instructions
    def remembered(ctx: RunContext[Deps]) -> str:
        if not memory.ENABLED:
            return ""
        parts = [memory.lessons_block(ctx.deps.domain) if ctx.deps.domain else memory.lessons_block("all"), ctx.deps.extra.get("hint", "")]
        return "\n\n".join(p for p in parts if p)

    @agent.instructions
    def active_domain(ctx: RunContext[Deps]) -> str:
        if not ctx.deps.domain:
            files = "\n".join(f"- {p}: {desc}" for p, desc in knowledge.index(None))
            return ("## No dataset is active yet\nThe user chooses the dataset by talking to you, there is no picker. Datasets available:\n"
                    f"{knowledge.routing_table()}\n\n"
                    "How to choose: if the question clearly belongs to one dataset (its topic, vocabulary, or a date range only one covers), call "
                    "switch_domain with a one-line reason, then read that domain's domain.md and glossary, and say which dataset you are using in your plan. "
                    "If both could fit or neither is clear, ask the user ONE question (ask_user) naming the options. For a greeting or "
                    "\"what can you do\", answer directly and describe both datasets with an example question each.\n\n"
                    f"## Files you can read now\n{files}")
        d = knowledge.DOMAINS[ctx.deps.domain]
        files = "\n".join(f"- {p}: {desc}" for p, desc in knowledge.index(ctx.deps.domain))
        others = ", ".join(f"{x.name} ({x.title})" for x in knowledge.DOMAINS.values() if x.name != d.name)
        return (f"## Active domain: {d.title} (`{d.name}`)\nOther datasets available through switch_domain: {others}. "
                "If the user's question clearly belongs to another dataset, switch (tell them); if it is unclear which dataset they mean, ask.\n\n"
                f"{knowledge.domain_intro(d.name)}\n\n## Date columns (use these for any period filter, with the type shown)\n"
                + "\n".join("- " + x for x in knowledge.date_columns(d.name)) + f"\n\n## Files you can read with read_knowledge\n{files}")

    @agent.tool
    async def save_lesson(ctx: RunContext[Deps], lesson: str) -> str:
        """Save ONE durable lesson for future questions: a rule you learned the hard way (a filter that selects nothing, a column that does not
        behave as its name suggests, a user correction that applies in general). Max 40 words, name the exact table/column/value, state the rule.
        Not for one-off facts, results or numbers. At most 2 per question."""
        d = ctx.deps
        if not memory.ENABLED:
            return "Memory is off."
        if d.extra.get("lessons_saved", 0) >= 2:
            return "Enough lessons saved for this question."
        row = memory.add_lesson(d.domain or "all", lesson, "analyst")
        if not row:
            return "Not saved (empty, too long or already known)."
        d.extra["lessons_saved"] = d.extra.get("lessons_saved", 0) + 1
        d.send(type="learned", lesson=row["text"], id=row["id"])
        return "Saved."

    @agent.tool
    async def list_knowledge(ctx: RunContext[Deps]) -> str:
        """List the knowledge files (shared skills and the active domain) with a one-line description each."""
        return "\n".join(f"{p}: {d}" for p, d in knowledge.index(ctx.deps.domain))

    @agent.tool
    async def read_knowledge(ctx: RunContext[Deps], path: str) -> str:
        """Load one knowledge file, e.g. 'domains/adventureworks/glossary.md' or 'shared/skills/dax_handoff/SKILL.md'."""
        ctx.deps.send(type="knowledge", action="read", path=path)
        return knowledge.read(ctx.deps.domain, path)

    @agent.tool
    async def search_schema(ctx: RunContext[Deps], query: str) -> str:
        """Find tables, columns and relationships of the active domain by keyword. Returns exact names with values and ranges."""
        need_domain(ctx)
        ctx.deps.send(type="knowledge", action="search_schema", path=query)
        return knowledge.search_schema(ctx.deps.domain, query)

    @agent.tool
    async def find_values(ctx: RunContext[Deps], terms: list[str]) -> str:
        """Look up real member values in the model (a product, country, promotion, brand) so filters use exact spellings."""
        need_domain(ctx)
        ctx.deps.send(type="knowledge", action="find_values", path=", ".join(terms))
        try:
            found = await asyncio.to_thread(executor.value_search, terms, knowledge.DOMAINS[ctx.deps.domain].dataset)
        except Exception as e:
            return f"value lookup failed: {str(e)[:200]}"
        lines = [f"{t}: " + ("; ".join(f"{h['table']}[{h['column']}] = {h['value']}" for h in hits) or "no match") for t, hits in found.items()]
        return "\n".join(lines)

    @agent.tool
    async def switch_domain(ctx: RunContext[Deps], domain: str, reason: str) -> str:
        """Switch to another data domain when the question belongs there. After switching, read its domain.md and glossary."""
        if domain not in knowledge.DOMAINS:
            raise ModelRetry(f"Unknown domain '{domain}'. Available: {', '.join(knowledge.DOMAINS)}")
        if domain == ctx.deps.domain:
            return f"Already using {knowledge.DOMAINS[domain].title}."
        ctx.deps.domain, ctx.deps.results, ctx.deps.plan_approved = domain, {}, False
        ctx.deps.send(type="domain", domain=domain, title=knowledge.DOMAINS[domain].title, reason=reason)
        return f"Switched to {knowledge.DOMAINS[domain].title}. Previous result tables are cleared. Read its domain.md and glossary.md, then plan."

    @agent.tool
    async def submit_plan(ctx: RunContext[Deps], interpretation: str, steps: list[str], scope: str, assumptions: list[str]) -> str:
        """Show the plan to the user and wait for approval. Call this before the first query_data of every new question."""
        need_domain(ctx)
        plan = {"interpretation": interpretation, "steps": steps, "scope": scope, "assumptions": assumptions}
        ctx.deps.send(type="plan", plan=plan)
        decision = await asyncio.to_thread(ctx.deps.approve, plan) if ctx.deps.approve else None
        if decision is None or decision.strip().lower() in ("", "approve", "approved", "ok", "yes"):
            ctx.deps.plan_approved = True
            return "Plan approved. Proceed."
        return "The user changed the plan: " + decision + "\nRevise the plan if needed and submit it again, or continue if their change is small."

    @agent.tool
    async def ask_user(ctx: RunContext[Deps], question: str) -> str:
        """Ask the user ONE clarifying question when a vague term changes the numbers and no sensible default exists."""
        ctx.deps.send(type="ask", question=question)
        reply = await asyncio.to_thread(ctx.deps.ask, question) if ctx.deps.ask else None
        return reply if reply else "The user cannot answer. State your assumption and continue."

    @agent.tool
    async def query_data(ctx: RunContext[Deps], handoff: Handoff) -> str:
        """Brief the DAX writer with one handoff, run its query in the model and return the table as r1, r2, ... for run_python."""
        d = ctx.deps
        need_domain(ctx)
        if not d.plan_approved and d.approve is not None:
            raise ModelRetry("Call submit_plan and wait for approval before querying data.")
        if d.queries >= MAX_QUERIES:
            return "No more queries are allowed for this question. Answer with what you have, or say what is missing."
        problems = knowledge.check_handoff_names(d.domain, handoff.tables, handoff.columns)
        if problems:
            raise ModelRetry("The handoff uses names the model does not have: " + "; ".join(problems) + ". Check search_schema and send a corrected handoff.")
        cprob, rendered = knowledge.check_conditions(d.domain, handoff.conditions)
        if cprob:
            raise ModelRetry("A filter does not fit the schema: " + "; ".join(cprob) + ". Fix the conditions (search_schema shows each column's type, range and values).")
        for c in handoff.conditions:   # the writer must see every filtered column in its column list
            if c.column.replace("'", "") not in [x.replace("'", "") for x in handoff.columns]:
                handoff.columns.append(c.column)
        handoff.filters = rendered + handoff.filters
        handoff.conditions = []
        import re
        if re.search(r"\byears?\b", handoff.request, re.I) and not any(re.search(r"year|monthkey|datekey", c, re.I) for c in handoff.columns):
            raise ModelRetry("The request groups or filters by year but the columns list has no column that holds a year, so the writer will invent one "
                             "(this model may have no calendar-year column at all: check the Date columns section). Use a real column: a fiscal-year column, "
                             "or ask for one row per month with the month key column and add the months up by year in run_python.")
        if re.search(r"\b(19|20)\d{2}\b", handoff.request) and not handoff.filters:
            raise ModelRetry("The request text names a year or date but there is no condition for it, and the writer will invent a date filter "
                             "from the prose. Put every period in `conditions` (e.g. Calendar[Year] = 2012, with the date columns listed in your "
                             "domain section). If the period is the whole dataset, remove the dates from the request text.")
        d.queries += 1
        name = f"r{d.queries}"
        d.send(type="handoff", name=name, step=handoff.name, handoff=handoff.model_dump())
        out = await writer.write_and_run(d, name, handoff.model_dump())
        d.send(type="query", name=name, step=handoff.name, status=out["status"], dax=out["dax"], writer=out["writer"],
               attempts=len(out["attempts"]), error=out.get("error"), columns=out["columns"], rows=out["rows"][:50], row_count=len(out["rows"]))
        if out["status"] == "error":
            return (f"{name}: FAILED after {len(out['attempts'])} attempts. Last error: {out.get('error')}\n"
                    "Change the request (simplify, split into two queries, or ask for a coarser grain and finish in Python).")
        d.results[name] = {"columns": out["columns"], "rows": out["rows"]}
        if len(out["rows"]) >= executor.MAX_ROWS:
            d.extra.setdefault("truncated", set()).add(name)
        sums = [f"{c}: {sum(r[i] for r in out['rows'] if isinstance(r[i], (int, float))):,.2f}" for i, c in enumerate(out["columns"])
                if out["rows"] and all(isinstance(r[i], (int, float)) or r[i] is None for r in out["rows"])]
        note = ("\nColumn sums (compare with the control totals): " + "; ".join(sums)) if sums else ""
        if len(out["rows"]) >= executor.MAX_ROWS:
            note += (f"\nWARNING: the result reached the {executor.MAX_ROWS:,}-row limit and is INCOMPLETE. Do not use it for totals or rankings. "
                     "Ask again at a coarser grain (aggregate inside the query, for example per country and month instead of per customer).")
        return f"{name} ok (writer={out['writer']}, attempts={len(out['attempts'])}):\n" + show_table(d.results[name]) + note

    @agent.tool
    async def run_python(ctx: RunContext[Deps], code: str) -> str:
        """Run standard-library Python on the result tables (variables r1, r2, ...: dicts with 'columns' and 'rows'). Use print().
        To chart a table you computed, call save_table("name", columns, rows) inside the code, then make_chart with source="name"."""
        d = ctx.deps

        def save_table(name, columns, rows):
            rows = [list(r) for r in rows]
            if rows and [str(c) for c in rows[0]] == [str(c) for c in columns]:
                rows = rows[1:]          # the header row is not data
            d.results[name] = {"columns": [str(c) for c in columns], "rows": rows}
            print(f"saved table {name}: {len(rows)} rows, columns {list(columns)}")

        text = _run_python(code, {**d.results, "save_table": save_table})
        ctx.deps.send(type="python", code=code, output=text[:1500])
        return text

    @agent.tool
    async def make_chart(ctx: RunContext[Deps], spec: ChartSpec) -> str:
        """Draw a chart in the chat from a retrieved or saved table. Use when the user asks for a plot, chart, heatmap or visual, or when a
        trend, comparison or cohort is clearer drawn. Read shared/skills/charts/SKILL.md first. Never plots incomplete data."""
        d = ctx.deps
        table = d.results.get(spec.source)
        if table is None:
            raise ModelRetry(f"There is no table named '{spec.source}'. Available: {', '.join(d.results) or 'none yet'}. Query the data first.")
        if spec.source in d.extra.get("truncated", set()):
            raise ModelRetry(f"{spec.source} hit the row limit and is incomplete, so it must not be plotted. Ask again at a coarser grain.")
        d.extra["chart_attempts"] = d.extra.get("chart_attempts", 0) + 1
        try:
            figure, summary = charts.build(spec, table)
        except charts.ChartError as e:   # a failed chart must never end the run: report it and let the analyst fix or skip it
            more = "Fix the spec and call make_chart again." if d.extra["chart_attempts"] < 5 else "Give up on the chart and answer in words and a table."
            return f"Cannot draw that chart: {e}. {more}"
        d.send(type="chart", name=spec.source, title=spec.title, chart=spec.chart, figure=figure, summary=summary)
        return f"Chart shown to the user: {spec.title} ({summary}). Describe what it shows in your answer; do not repeat the data as a table."

    return agent, model_name
