# evaluation: end-to-end agent tests

| File | Purpose |
|---|---|
| `agent_questions.jsonl` | Question set with independently computed gold answers |
| `make_agent_questions.py` | Builds the set from the raw tables |
| `agent_eval.py` | Runs the agent on the set and scores answers (memory disabled for repeatability) |
| `ab_writer_guidance.py` | A/B test of the writer guidance lines |
| `results/` | Run logs (git-ignored) |

Results are summarised in [docs/evaluation.md](../docs/evaluation.md). Writer-only benchmarks live in [`adapter/benchmark/`](../adapter/benchmark).
