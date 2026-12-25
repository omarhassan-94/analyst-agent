"""Runs the 5 never-trained free-form questions through the Pydantic AI agent (plan auto-approved) and prints answer next to gold.
    PYTHONPATH=src .venv/bin/python evaluation/agent_eval.py [--limit N] [--domain adventureworks]
Results: evaluation/results/pai-<timestamp>.jsonl"""
import os
os.environ.setdefault('ANALYST_MEMORY', 'off')   # keep evals blind: no remembered hints or lessons
import argparse, json, pathlib, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent.app import run as R  # noqa: E402

p = argparse.ArgumentParser(); p.add_argument("--limit", type=int, default=0); p.add_argument("--domain", default="adventureworks"); p.add_argument("--only", default=""); p.add_argument("--set", default="freeform", choices=["freeform", "new"]); a = p.parse_args()
if a.set == "new":
    qs = [dict(q, gold_result=q["gold"] or {"rows": ["MUST DECLINE: " + q["note"]]}) for q in map(json.loads, open(ROOT / "evaluation/agent_questions.jsonl"))][: a.limit or 99]
    if a.only: qs = [q for q in qs if q["id"] in a.only.split(",")]
else:
    qs = [q for q in map(json.loads, open(ROOT / "adapter/benchmark/freeform/questions.jsonl")) if not q["id"].endswith("-old")][: a.limit or 99]
out = ROOT / "evaluation/results" / f"agent-{a.set}-{os.environ.get('WRITER_MODE', 'finetuned')}-{int(time.time())}.jsonl"
for q in qs:
    s = R.Session(domain=q.get("domain", a.domain))
    try:
        res = R.run_turn_sync(s, q["question"], emit=lambda ev: None)
        text = R.format_answer(res)
    except Exception as e:
        res, text = {"error": str(e)}, f"ERROR {type(e).__name__}: {str(e)[:300]}"
    print("\n=====", q["id"], q["question"], "\n", text, "\n(gold:", json.dumps(q["gold_result"]["rows"][:6]), ")", flush=True)
    open(out, "a").write(json.dumps({"id": q["id"], "result": res, "gold": q["gold_result"]}, default=str) + "\n")
print("saved", out)
