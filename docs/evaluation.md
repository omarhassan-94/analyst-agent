# Evaluation

Three layers are measured separately: the writer alone, the writer on a different data model, and the whole agent.

All numbers are execution accuracy: the generated query must run, and its result must match an answer computed independently in Python from the raw tables (never from DAX).

## 1. Writer benchmark (AdventureWorks)

Two benchmark variants: **A** (single pass) and **B** (a harder, pooled variant). Each is run on original names and on **renamed schemas**.

| Model | A original | A renamed | B original | B renamed |
|---|---|---|---|---|
| Gemma 4 E4B (base) | 7% | 6% | 62% | 58% |
| Fine-tuned v1 | 87% | 79% | | |
| Fine-tuned v2 | **93%** | 83% | 95% | 82% |

Other base models on variant B (pooled): Gemma 60%, Granite 58%, Qwen2.5-Coder 51%, Qwen3.5-9B 48.5%, Qwen3.5-4B 41%, Ministral 18.5%.

## 2. A different model (Contoso)

A second semantic model the writer never trained on, with its own benchmark built the same way.

| | Base | v2 |
|---|---|---|
| Overall (A) | 19% | 83% |
| Overall (B) | | 82% |
| basic / summary / time (A) | | 91% / 73% / 85% |

## 3. Generalisation limits

| Test | v2 result |
|---|---|
| Free-form questions, 5 (A / B) | 3/5, 2/5 |
| Held-out question shapes (A / B) | 2/92, 6/92 |
| Same held-out shapes, writer alone through the agent loop with 2 retries | 4/46 (9%) |

The writer does **not** generalise to question shapes it has never seen. This is the reason the system has two agents: the analyst decomposes unfamiliar questions into shapes the writer handles and finishes the calculation in Python.

## 4. End-to-end agent

The full cycle: a business question goes in, the analyst plans (auto-approved here), briefs the writer, queries Fabric, calculates and answers. The answer is compared with the gold result by hand. The 17 questions are 8 Contoso, 5 AdventureWorks, 3 harder questions that need decomposition, and 1 that must be declined. Memory is off, so every run is blind.

| Writer mode | Correct | Notes |
|---|---|---|
| Fine-tuned adapter | 15/17 | declined the unanswerable question but for the wrong reason (it blamed the wrong dataset); one count off (see below) |
| Skill (general model) | 16/17 | one count off (see below) |

Both modes share the same analyst, so most of the difference between them is run-to-run variation, not the writer. The one miss they share: "customers who last ordered more than 365 days before 2020-06-15" returned 678 against a gold of 689. It is open and probably a date-boundary difference between the analyst's reading and the gold query. Two gold answers were originally wrong (a one-way date-filter trap) and were corrected after the agent exposed them. Earlier development runs scored 17/17 with the adapter, so treat these as single-run results on a small set, not statistical claims.

Earlier runs also measured the adapter's first-try success inside agent runs at about 76% (about 83% with retries).

## 5. Writer guidance A/B

On 40 real handoffs, 29 ran with and without the two guidance lines; the guidance is neutral. The schema check, by contrast, would have blocked 25 of 74 failing attempts and 0 of 91 successful ones. Script: [`evaluation/ab_writer_guidance.py`](../evaluation/ab_writer_guidance.py).

## 6. Skill writer versus fine-tuned adapter

`WRITER_MODE=skill` replaces the adapter with a general model (here the analyst's own model, a 35B mixture-of-experts) guided by the skill files in `knowledge/writer_skill/`, which hold the same templates as worked examples. Same prompts, one attempt per question, condition A (no examples in the prompt), scored by running each query in Fabric.

| Test | Base Gemma 4B | Adapter v2 | Skill (35B) |
|---|---|---|---|
| Benchmark, original names | 7% | **93%** | 68% |
| Benchmark, renamed schemas | 6% | **83%** | 72% |
| Contoso (never trained) | 19% | **83%** | 76% |
| Held-out question shapes (92) | | 2% (2/92) | **39% (36/92)** |
| Free-form (5) | | 3/5 | **4/5** |
| End-to-end agent (17) | | 15/17 | 16/17 |

Reading the table:
- On the shapes the adapter was trained for, the adapter is clearly better, and it is a 4B model that runs far cheaper.
- On question shapes it never saw, the skill writer solves 39% against 2%: a large general model generalises from worked examples where the small model does not.
- The two are not an equal contest: the skill model is much larger, and the skill examples come only from the training split (no benchmark or held-out question appears in them).
- Inside the full agent the difference mostly disappears, because the analyst already decomposes questions into shapes both writers handle.

## Running it

See [reproducing.md](reproducing.md). To compare modes, set `WRITER_MODE` in `.env` and run `adapter/scripts/predict_skill.py` (writer only) or `evaluation/agent_eval.py --set new` (whole agent). Score summaries live under `adapter/benchmark/results/`; per-question prompts and prediction dumps are not published.
