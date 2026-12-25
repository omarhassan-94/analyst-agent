# knowledge: what the analyst reads

Plain markdown the analyst loads on demand (progressive disclosure).

- `shared/` – the analyst system prompt and skills (clarifying, planning, DAX handoff, charts, Python calculation)
- `domains/<name>/` – one folder per semantic model: `domain.md` (overview, control totals), `schema.md`, `quirks.md` (engine and data pitfalls), and example questions

- `writer_skill/` – the DAX-writing skill used when `WRITER_MODE=skill`: `SKILL.md` plus worked-example references generated from the training split

To add a model, copy a domain folder, update the files, and register it in `src/analyst_agent/app/knowledge.py`. See [docs/agent.md](../docs/agent.md).
