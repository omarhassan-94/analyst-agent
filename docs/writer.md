# The DAX writer

The writer is a small model fine-tuned to turn a **structured request** into one DAX query. It is deliberately narrow: it does not plan, clarify or interpret results. The analyst agent does that and hands the writer a precise request.

- **Base model:** `google/gemma-4-E4B-it`
- **Method:** LoRA (parameter-efficient fine-tuning), merged or served as an adapter
- **Adapter:** published on Hugging Face (see the [README](../README.md))
- **Code:** [`adapter/`](../adapter)

## Input and output contract

The writer receives a system prompt (kept in [`src/analyst_agent/writer_prompt.py`](../src/analyst_agent/writer_prompt.py)) and a request with these keys:

| Key | Meaning |
|---|---|
| `request` | The question in one or two sentences |
| `tables` | Tables the query may use |
| `columns` | Exact `Table[Column]` names the query may use |
| `measures` | Existing measures it may reference |
| `filters` | Filters in the trained phrasing |
| `output_columns` | Names and order of the result columns |
| `sort` | Sort order and row limit |

It answers with a single DAX query and nothing else. At serving time the agent adds two short guidance lines after the trained prompt and rejects queries that reference columns not in the schema before they reach the engine (`src/analyst_agent/app/dax_check.py`).

## Skill mode: a general model instead of the adapter

The same agent can run without the adapter. With `WRITER_MODE=skill` in `.env`, the writer is a general model (the analyst's own model by default) guided by a DAX-writing skill in [`knowledge/writer_skill/`](../knowledge/writer_skill): `SKILL.md` holds the output rules and an index, and `references/` holds worked examples per kind of question (aggregates, period comparison, cohorts, retention and sets, run rate, distributions, co-purchase, price/volume/mix, margin). The model opens only the reference it needs through a `read_reference` tool. The examples come from the verified training split (`adapter/scripts/make_writer_skill.py`), so both modes see the same templates, one as weights and one as documents. Everything else is identical: the same handoff, schema check, retries and engine.

| `.env` setting | Meaning |
|---|---|
| `WRITER_MODE` | `finetuned` (default) or `skill` |
| `WRITER_SKILL_MODEL` | model for skill mode; empty means `ANALYST_MODEL` |
| `WRITER_SKILL_BASE_URL`, `WRITER_SKILL_API_KEY` | endpoint for skill mode; empty means OpenRouter |

Measured against the adapter on the same prompts, the skill writer is weaker on the trained shapes (68% to 76% against 83% to 93%) and much stronger on never-trained ones (39% against 2%). The full table is in [evaluation.md](evaluation.md). To reproduce it, run `adapter/scripts/predict_skill.py` and the scoring scripts, or `evaluation/agent_eval.py` once per mode.

## Training data

The training data is **synthetic**. It was generated with an LLM-assisted pipeline, and every example was **validated against the real semantic models in Microsoft Fabric**: the DAX is executed and its result is compared with an answer computed independently in Python from the raw tables. Only examples that pass are kept.

- Question families cover totals, ranking, period comparison, trends, thresholds, cohorts, retention, set logic, time gaps, distributions, run rate, co-purchase, customer value, price/volume/mix and more.
- Each example is replayed under several **renamed schemas** (different table, column and measure names), so the model learns to use the names it is given instead of memorising one model.
- Benchmark questions and some whole question shapes are **held out** from training.
- Final v2 set: 2,784 training and 108 validation examples.
- The dataset is not published.

## Training

| Setting | Value |
|---|---|
| LoRA rank / alpha / dropout | 16 / 32 / 0 |
| Target modules | all linear layers |
| Precision | bf16 |
| Learning rate | 2e-4, cosine schedule |
| Epochs | 3 |
| Effective batch size | 16 |
| Max sequence length | 2048 |
| Loss | on the answer tokens only |
| Checkpoint | best by validation loss |

Training runs on a single Colab GPU: [`adapter/colab/train_lora.py`](../adapter/colab/train_lora.py), driven by `adapter/notebooks/09_finetune_v2.ipynb`.

## Results

Execution accuracy on the benchmark (the query must run and return the expected result). Full tables and caveats are in [evaluation.md](evaluation.md).

| Benchmark | Base | v1 | v2 |
|---|---|---|---|
| AdventureWorks, original names | 7% | 87% | **93%** |
| AdventureWorks, renamed schemas | 6% | 79% | 83% |
| Contoso (a different model, never trained on) | 19% | | 83% |

## Limitations

- It writes the query it is asked for. It does not decide *which* question to ask; that is the analyst's job.
- Accuracy drops on question shapes it never saw: on held-out shapes it solved only a small fraction in a single pass (see evaluation).
- Trained on two sales-style models. Other domains need new examples and a new knowledge base.
- Results are capped by the Fabric result limit (5,000 rows) when run through the agent.
