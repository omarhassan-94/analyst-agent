# Architecture

![overview](images/tandem-overview.svg)

## Components

| Component | Role | Where |
|---|---|---|
| Analyst agent | Understands the question, proposes a plan, briefs the writer, validates and combines results, draws charts, writes the answer. Built with Pydantic AI. | `src/analyst_agent/app/analyst.py` |
| DAX writer | Turns one structured brief into one DAX query. Either a Gemma 4 E4B model with a LoRA adapter trained in this project, or a general model guided by skill files (`WRITER_MODE`). Both sit behind an OpenAI-compatible API. | `src/analyst_agent/app/writer.py`, `adapter/` |
| Fabric client | Signs in, runs read-only DAX and value searches through the Fabric IQ MCP server. Standard library only. | `src/analyst_agent/fabric.py`, `executor.py` |
| Knowledge base | Progressive-disclosure markdown: shared skills plus one folder per dataset (vocabulary, quirks, playbooks, schema). | `knowledge/` |
| Chat server and page | Streams both agents' work live; plan approval; saved chats; memory panel. Standard library server, no front-end build. | `src/analyst_agent/app/chat.py` |

## The handoff contract

The analyst and the writer communicate through one JSON request. It is the same format the writer was trained on, so the writer sees at run time exactly what it saw in training.

```json
{
  "request": "Total sales amount by product category for calendar year 2012.",
  "tables": ["Sales", "Calendar", "ProductCategory"],
  "columns": ["Sales[SalesAmount]", "Calendar[Year]", "ProductCategory[ProductCategory]"],
  "measures": [],
  "filters": ["Calendar[Year] = 2012"],
  "output_columns": ["Category", "Total Sales"],
  "sort": "Total Sales descending"
}
```

The request never contains a formula. The analyst states *what* is wanted and *where* the data lives; the writer decides *how* to express it in DAX.

## One question, step by step

1. **Route.** The analyst picks the dataset from the question's vocabulary and date range, or asks one question if it is unclear. There is no dataset picker.
2. **Read.** It loads only the knowledge it needs (the dataset's overview and glossary, then more on demand).
3. **Plan.** It proposes an interpretation, steps and assumptions. The page shows the plan; nothing queries data until it is approved or changed.
4. **Brief.** For each step it sends a typed handoff. Before the writer sees it, the system checks that every table and column exists and that every filter value fits its column's type, range and the period the data covers. Failures return to the analyst with an explanation.
5. **Write and check.** The writer produces a query, streamed to the page. Before it runs, a scan refuses any column that does not exist in the schema (including invented hierarchy levels such as `Date[Date].[Year]`).
6. **Run.** The query runs read-only in Fabric. An engine error goes back to the writer for a corrected query (a small number of retries, with the request restated so it stays in its trained format). An empty result goes back to the analyst, because it is almost always a wrong filter, not a writer slip.
7. **Combine.** The analyst finishes the calculation in a Python sandbox (shares, rates, rankings, comparisons across several results), reconciles against the dataset's control totals, and draws a chart if useful.
8. **Answer.** Key numbers first, then the definitions and assumptions used.
9. **Learn.** The solved question and, if a query failed and was fixed, a one-line lesson are stored for next time.

## Safety properties

- **Read-only.** A DAX query cannot modify data. The Python sandbox has no file, network or import access.
- **No silent truncation.** Results are capped at 5,000 rows; a capped result is flagged and refused for totals and rankings.
- **Plan approval** before any data is touched.
- **Names are validated** on both sides of the writer: before (the handoff) and after (the query).
- **Knowledge reads are jailed** to the shared skills and the active dataset.
- **Secrets stay local.** Only a refresh token is stored, outside the repository, owner-readable.

## Why the analyst decomposes

Measured on question shapes the writer has never seen, one-shot accuracy is low (see [evaluation](evaluation.md)). The analyst therefore splits a new question into simple queries the writer handles (for example monthly totals per country), then does the final step in Python. This is the main reason the full agent outperforms the writer alone on hard questions.

## Extending it

- **A new dataset:** add a folder under `knowledge/domains/`, generate its schema notes with `scripts/profile_domain.py` and `scripts/build_domain_knowledge.py`, write its overview, glossary and quirks, and register it. See [reproducing](reproducing.md) and the [refresh proposal](semantic_layer_refresh.md).
- **A new chart template:** add it to the chart builder and the chart skill.
- **A different writer model:** point `WRITER_BASE_URL` and `WRITER_MODEL` at any OpenAI-compatible server.
