"""A/B: does the short guidance appended to the writer's trained system prompt change how often a query runs?
Takes real handoffs from logs/agent_runs.jsonl, sends each to the writer with and without the guidance (single shot, no retries), runs the DAX.
    PYTHONPATH=src .venv/bin/python evaluation/ab_writer_guidance.py [N]"""
import json, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyst_agent import executor, models  # noqa: E402
from analyst_agent.app import dax_check, writer  # noqa: E402
from analyst_agent.app.writer import clean  # noqa: E402
from analyst_agent import writer_prompt as prompts  # noqa: E402

models.load_env()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
seen, items = set(), []
for l in open(ROOT / "logs" / "agent_runs.jsonl"):
    d = json.loads(l)
    if d.get("version") != "pydantic-ai":
        continue
    for e in d["events"]:
        if e["type"] == "handoff":
            req = {k: e["handoff"][k] for k in writer.REQUEST_KEYS if k in e["handoff"]}
            key = json.dumps(req, sort_keys=True)
            if key not in seen:
                seen.add(key); items.append((d["domain"], req))
items = items[-N:]
chat = models.writer_chat()


def run(args):
    domain, req, guided = args
    sysmsg = prompts.SYSTEM + ("\n\n" + writer.GUIDANCE if guided else "")
    try:
        dax = clean(chat([{"role": "system", "content": sysmsg}, {"role": "user", "content": prompts.request_text(req)}]))
        bad = dax_check.invented_refs(dax, domain)
        t = executor.run(dax, 200, knowledge_ds[domain])
        return ("ok" if t["rows"] else "empty", bad)
    except executor.QueryError as e:
        return ("error", dax_check.invented_refs(dax, domain))
    except Exception as e:
        return ("fail:" + type(e).__name__, [])


from analyst_agent.app import knowledge  # noqa: E402
knowledge_ds = {k: v.dataset for k, v in knowledge.DOMAINS.items()}
jobs = [(d, r, g) for d, r in items for g in (False, True)]
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(run, jobs))
for g in (False, True):
    rs = [r for (d, q, gg), r in zip(jobs, res) if gg == g]
    n = len(rs)
    print(f"guidance={'on ' if g else 'off'}: ran ok {sum(r[0]=='ok' for r in rs)}/{n}, empty {sum(r[0]=='empty' for r in rs)}, engine error {sum(r[0]=='error' for r in rs)}, "
          f"invented-column {sum(bool(r[1]) for r in rs)}, other {sum(r[0].startswith('fail') for r in rs)}")
