# Agent reference

How the analyst agent is built and configured. For the big picture see [architecture](architecture.md).

## Running it

```bash
python -m analyst_agent.app.chat                  # chat page at http://127.0.0.1:8765
python -m analyst_agent.app.run "Top 5 categories by sales in 2012" --domain contoso --trace --no-plan-wait
```

The command-line runner prints the trace (what was read, each handoff, each writer attempt, each result) and the answer. `--no-plan-wait` approves the plan automatically, which is what the evaluations use.

Configuration is read from `.env` (see `.env.example`): Fabric identifiers, the analyst model endpoint and key, the writer endpoint, and two optional switches (`ANALYST_MEMORY=off`, `WRITER_GUIDANCE=off`).

## Tools the analyst can call

| Tool | Purpose |
|---|---|
| `list_knowledge`, `read_knowledge` | Load skills and dataset notes on demand (progressive disclosure) |
| `search_schema` | Find tables and columns, with types, ranges and listed values |
| `find_values` | Look up real member values (a country, a product, a promotion) with Fabric IQ value search |
| `switch_domain` | Select the dataset from the conversation |
| `submit_plan` | Show the plan and wait for approval or a change |
| `ask_user` | Ask one clarifying question when a term changes the numbers and no sensible default exists |
| `query_data` | Send a typed handoff to the writer, run the query, return the table as `r1`, `r2`, ... |
| `run_python` | Calculate over the tables in a sandbox; `save_table` stores derived tables for charting |
| `make_chart` | Draw a chart from a retrieved or saved table |
| `save_lesson` | Store one durable lesson for future questions |

`query_data` refuses to run before the plan is approved, when no dataset is active, when a name is not in the schema, when a filter does not fit the column, or when the question budget (six queries) is spent.

## Knowledge base

```
knowledge/
  shared/
    analyst_system.md             the analyst's system prompt
    skills/
      analytical_method/          how to plan, check, reconcile and answer
      dax_handoff/                the handoff format, filter phrasings, measured writer limits
      charts/                     when and how to chart; the cohort heatmap recipe
  domains/<dataset>/
    domain.md                     overview, coverage, control totals, what it cannot answer
    glossary.md                   business terms and defaults (fiscal vs calendar year, "best", "loyal")
    quirks.md                     data traps found while testing
    playbooks.md                  worked patterns for common questions
    schema.md, schema_index.json  generated from the model (tables, columns, types, relationships)
    table_notes.json, profile.json  generated notes and profile
```

Only a short index is always in the prompt; files are read when needed and reads are jailed to the shared skills and the active dataset. Every number in the hand-written files was verified against the model. `scripts/profile_domain.py` and `scripts/build_domain_knowledge.py` regenerate the generated files.

## Typed conditions

A filter on a column is a structured condition, not prose:

```json
{"column": "Calendar[Year]", "op": "=", "values": ["2012"]}
{"column": "Date[Date]", "op": "between", "values": ["2019-07-01", "2020-06-30"]}
```

Before the writer sees it, `check_conditions` verifies that the column exists, the value fits its type (integers are numbers, dates are `YYYY-MM-DD`, text must be one of the listed values), the value lies inside the column's range, and the period overlaps the data that exists. A filter that selects nothing is refused and the analyst tells the user instead of querying. Valid conditions are rewritten into the phrasing the writer was trained on. A request that mentions a year or date with no condition is bounced, because the writer would otherwise infer a filter from the prose and invent a column for it.

## Writer guardrails

- **Before running:** `dax_check` rejects any `Table[Column]` that does not exist in the schema and any hierarchy level the request never offered. Measured on logged attempts, it flagged none of the queries that worked and would have caught about a third of the ones that failed.
- **Retries:** an engine error returns to the writer with the request restated and the exact column list. An empty result is *not* retried by the writer; it returns to the analyst.
- **Prompt:** two lines of guidance follow the trained system prompt (use only the listed columns, never invent one). An A/B test on 40 real handoffs showed no measurable difference (29/40 ran either way), so the validator is what enforces the rule.

## Charts

Templates: bar (vertical or horizontal), stacked bar, line, area, scatter, pie, heatmap, and **cohort heatmap**. Figures are built as plain Plotly dicts from a retrieved table and drawn by Plotly.js in the page (hover for values, drag to zoom, double-click to reset).

The cohort heatmap shows one row per acquisition cohort (oldest on top, with the cohort size), one column per months since first order, and the percentage in each cell; periods a cohort has not reached are blank, and the colour scale ignores month 0 (always 100%) so later months stay readable. It is fed by the writer's trained `cohort_retention` handoff. Recipe: `knowledge/shared/skills/charts/references/cohort_heatmap.md`.

Charts refuse incomplete data (a truncated result), more than 40 bar categories or 12 pie slices, and heatmaps larger than 60 by 40.

## Sessions and memory

- **Sessions** are saved to `data/sessions/` after every question (title, dataset, the full feed for replay, the model message history, derived tables). The sidebar lists them; opening one replays the feed and the next question continues with the saved context. `?sid=<id>` opens a specific chat.
- **Memory** (`data/memory/`, one memory shared by all chats):
  - *Solved questions:* a question answered successfully is stored with the handoffs that ran cleanly. A similar later question (enough common words, same years and numbers) gets them as a head start. Only handoffs are reused; data is always re-queried.
  - *Lessons:* after a turn in which a query failed and a later one worked, a model distils the pair into one rule of at most 40 words; the analyst can also save one itself. The newest twelve for the active dataset are added to its instructions. The lesson writer is told to describe what worked and never to guess a cause, and it reads the dataset's notes first. Near-duplicates are dropped. The sidebar lists every lesson with a control to delete it, and both stores are plain JSONL you can edit.
  - Evaluations run with `ANALYST_MEMORY=off` so they stay blind.

## The chat page

One chronological feed per question: what the analyst read, the plan card (it turns to "Approved" in place), each handoff, the writer typing its query, each retry with the engine's error, calculations, charts, then the answer. A pending plan or question is answered in the main input box. If the connection drops mid-turn the page reconnects and replays the turn.

## Run log

Every turn appends a record (question, dataset, handoffs, every writer attempt with its DAX and error, calculations, tokens, seconds) to `logs/agent_runs.jsonl`, which stays local.


## Writer mode

`WRITER_MODE` in `.env` chooses how DAX is written: `finetuned` (the LoRA adapter on its own endpoint, the default) or `skill` (a general model following the skill files in `knowledge/writer_skill/`). See [writer.md](writer.md).
