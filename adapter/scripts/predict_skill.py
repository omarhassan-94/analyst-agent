"""Write DAX for a benchmark prompt file with the skill writer (a general model plus knowledge/writer_skill/), one attempt per question.

The prompt files are the ones the fine-tuned writer is scored on, so the numbers are directly comparable. Only condition A (no
examples in the prompt) is run, because the skill supplies the examples. Model and endpoint come from .env (WRITER_SKILL_MODEL,
defaulting to ANALYST_MODEL). Resumable: finished keys are skipped.

    python adapter/scripts/predict_skill.py bench|contoso|heldout|freeform [more]
Writes adapter/benchmark/predictions/[<set>/]skill-<model>.jsonl, ready for the scoring scripts.
"""
import asyncio
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent.app import writer  # noqa: E402

PROMPTS = ROOT / "adapter" / "benchmark" / "prompts"
PRED = ROOT / "adapter" / "benchmark" / "predictions"
WORKERS = 6
TARGETS = {"bench": ("bench_prompts.jsonl", ""), "contoso": ("contoso_prompts.jsonl", "contoso"),
           "heldout": ("heldout_prompts.jsonl", "heldout"), "freeform": ("freeform_prompts.jsonl", "freeform")}


async def one(agent, row, model, sem):
    request = row["messages"][-1]["content"]
    async with sem:
        for attempt in range(3):
            try:
                run = await agent.run(request)
                raw = run.output
                break
            except Exception as e:  # rate limit or endpoint hiccup: wait and retry, never count it as a model error
                raw, err = "", str(e)
                await asyncio.sleep(5 * (attempt + 1))
        else:
            print("failed", row["key"], err[:120])
    return {"key": row["key"], "set": row["set"], "id": row["id"], "condition": row["condition"], "model": model,
            "dax": writer.clean(raw), "raw": raw}


async def run_target(name):
    fname, sub = TARGETS[name]
    chat = writer.skill_chat()
    slug = re.sub(r"[^a-z0-9.]+", "-", chat.model.lower()).strip("-")
    out = PRED / sub / f"skill-{slug}-{name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in open(out)} if out.exists() else set()
    rows = [r for r in map(json.loads, open(PROMPTS / fname)) if r["condition"] == "A" and r["key"] not in done]
    print(f"{name}: {len(rows)} to write, {len(done)} already done -> {out.relative_to(ROOT)}", flush=True)
    agent, sem = writer._skill_agent(chat), asyncio.Semaphore(WORKERS)
    with open(out, "a") as f:
        for coro in asyncio.as_completed([one(agent, r, chat.model, sem) for r in rows]):
            f.write(json.dumps(await coro) + "\n")
            f.flush()


if __name__ == "__main__":
    for target in sys.argv[1:] or TARGETS:
        asyncio.run(run_target(target))
