# Tandem

**Ask your data anything.** Tandem is an **analyst agent** that answers business questions over Power BI semantic models in Microsoft Fabric. It understands the question, proposes a plan you approve, briefs a specialist model, checks the numbers, calculates, charts and writes the answer. The specialist is a **DAX writer** that turns a structured brief into a DAX query, and you choose how it is built: a small **fine-tuned model** (Gemma 4 E4B plus a LoRA adapter trained in this project), or a **general model guided by skill files** (the analyst's own model, no fine-tuning). One setting in `.env` switches between them.

You see both agents work: the analyst's plan (which you approve before anything runs), the writer typing its query, every retry with the engine's error, the calculations, charts, and the final answer.

![two agents, one answer](docs/images/tandem-overview.svg)

## Why two agents

A small model fine-tuned on one narrow job is cheap and fast, and it writes DAX very reliably for question shapes it has seen. It is poor at planning, ambiguity and arithmetic over several results. A large model is the opposite. Splitting the work lets each do what it is good at: the analyst decomposes a question into simple, well-specified queries the writer handles, then finishes the calculation in Python.

The writer is deliberately swappable so the two approaches can be compared on the same questions:

| `WRITER_MODE` | The writer is | Strength |
|---|---|---|
| `finetuned` (default) | Gemma 4 E4B + the LoRA adapter, served on your own endpoint | Very reliable on trained shapes, small and cheap |
| `skill` | A general model (by default the analyst's own) following the skill files in [`knowledge/writer_skill/`](knowledge/writer_skill) | No training needed; copes better with shapes never trained |

Results for both are below and in [docs/evaluation.md](docs/evaluation.md).

## What it does

- **Plan first, then run.** The analyst proposes an interpretation and steps; nothing queries the data until you approve or change the plan.
- **Typed, validated briefs.** Every filter is stated as a typed condition (column, operator, value) and checked against the schema, the column's type, and the period the data actually covers before the writer sees it. A query that mentions a column that does not exist is refused before it reaches the engine.
- **Several datasets, chosen by conversation.** Domain knowledge (vocabulary, quirks, control totals, playbooks) is loaded on demand per dataset. Two ship with the project: AdventureWorks Sales and Contoso Sales.
- **Charts.** Bar, stacked bar, line, area, scatter, pie, heatmap and a **cohort retention heatmap**, drawn only from data that was actually retrieved.
- **Chats and memory.** Conversations are saved and can be reopened. The agent remembers questions it answered and lessons from its mistakes, and uses them to start faster and avoid repeating errors.
- **Read-only.** DAX queries cannot change data, and results are capped to keep answers honest (a truncated result is flagged, never silently used).

## Results

**The agent (analyst + writer)**, 17 questions written after the system was built, run end to end with memory off: **15/17 with the fine-tuned adapter and 16/17 with a general model following the skill files** (`WRITER_MODE`, see [docs/writer.md](docs/writer.md)). The set includes a question that must be declined and three that need decomposition. Method and caveats: [docs/evaluation.md](docs/evaluation.md).

**The DAX writer on its own**, judged by running each query in Fabric and comparing with an independently computed answer ("A" = no examples in the prompt):

| Test | Base Gemma 4B | Fine-tuned adapter | Skill writer (general model) |
|---|---|---|---|
| 100 question benchmark, original names (A) | 7% | **93%** | 68% |
| Same, unseen column names (A) | 6% | **83%** | 72% |
| Contoso, a data model never seen in training (A) | 19% | **83%** | 76% |
| Question shapes never trained (A) | not run | 2% | **39%** |

The writer is strong on shapes it was trained on and weak on genuinely new ones. That is why the analyst decomposes questions, and why a validator catches the writer's typical mistakes before they run. The skill writer shows the reverse profile: weaker on trained shapes, far better on new ones, at the cost of a much larger model. The full comparison and its caveats are in [docs/evaluation.md](docs/evaluation.md).

## Quick start

Requirements: Python 3.10+, a Microsoft Fabric workspace with the semantic models, an OpenAI-compatible endpoint for the analyst model (OpenRouter by default; any other provider via `ANALYST_BASE_URL` and `ANALYST_API_KEY`), and a DAX writer: either the published adapter served by vLLM, or no extra endpoint at all with `WRITER_MODE=skill` (see [docs/writer.md](docs/writer.md)).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env          # fill in your own values; never commit .env
python -m analyst_agent.app.chat      # open http://127.0.0.1:8765
```

The first Fabric query opens a browser sign-in; only a refresh token is saved, outside the project. Run the tests with `pytest`.

## Repository layout

| Path | What is in it |
|---|---|
| [`src/analyst_agent/`](src/analyst_agent) | The agent: tools, validators, charts, memory, sessions, chat server, Fabric client |
| [`knowledge/`](knowledge) | What the analyst knows: shared skills and one folder per dataset |
| [`evaluation/`](evaluation) | End-to-end evaluation of the agent |
| [`scripts/`](scripts) | Utilities for the agent's knowledge base and Fabric access |
| [`docs/`](docs/README.md) | Architecture, agent reference, writer, evaluation, reproduction |
| [`tests/`](tests) | Unit tests for the logic that does not need Fabric or a model |
| [`adapter/`](adapter/README.md) | Supporting tooling for the DAX writer: data generation, training, benchmark, model card |

## The DAX writer

Two writers ship with the project (see the table under *Why two agents*). The skill writer is plain files in `knowledge/writer_skill/` and needs nothing else. The fine-tuned LoRA adapter is published on Hugging Face with its model card: **[OmarHassan-94/tandem-dax-writer-gemma-4-e4b-lora](https://huggingface.co/OmarHassan-94/tandem-dax-writer-gemma-4-e4b-lora)**. The training data is synthetic, generated with an LLM and every query validated by running it against the datasets in Fabric; it is not redistributed. [docs/writer.md](docs/writer.md) describes how it was built and how to reproduce it.

## Limitations

- Needs a Fabric semantic model reachable through the Fabric IQ MCP server and an account that can read it.
- The fine-tuned writer was trained on AdventureWorks-style schemas; new data models score lower until measured (83% on Contoso). New question shapes need the analyst to decompose them.
- The datasets are public samples; this is a research and portfolio project, not a hardened product.

## Acknowledgements

Built on [Pydantic AI](https://ai.pydantic.dev), [Plotly.js](https://plotly.com/javascript/) (MIT, fetched on first run), Google's Gemma 4 E4B, Hugging Face `transformers`/`peft`, vLLM, and Microsoft's AdventureWorks and Contoso sample models.

## License

Code: [MIT](LICENSE). The adapter weights are subject to the [Gemma Terms of Use](https://ai.google.dev/gemma/terms).
