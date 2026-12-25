"""Saves chat sessions to disk so they survive restarts and can be listed, reopened and continued."""
from __future__ import annotations

import json
import re
import time

from pydantic_ai.messages import ModelMessagesTypeAdapter

from .. import models

DIR = models.ROOT / "data" / "sessions"
SKIP = {"writer_delta"}   # the finished query arrives in writer_dax; the typing animation is not worth storing


def _file(sid):
    return DIR / (re.sub(r"[^a-zA-Z0-9_-]", "", sid) + ".json")


def save(sid, chat):
    DIR.mkdir(parents=True, exist_ok=True)
    doc = {"sid": sid, "title": chat.title, "created": chat.created, "updated": time.time(), "domain": chat.session.domain,
           "turns": chat.turns, "results": chat.session.results,
           "history": json.loads(ModelMessagesTypeAdapter.dump_json(chat.session.history))}
    tmp = _file(sid).with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, default=str))
    tmp.replace(_file(sid))


def load(sid):
    p = _file(sid)
    if not p.exists():
        return None
    doc = json.loads(p.read_text())
    doc["history"] = ModelMessagesTypeAdapter.validate_python(doc.get("history", []))
    return doc


def listing():
    out = []
    for p in DIR.glob("*.json") if DIR.exists() else []:
        try:
            d = json.loads(p.read_text())
            out.append({"sid": d["sid"], "title": d["title"], "domain": d.get("domain"), "updated": d["updated"], "turns": len(d["turns"])})
        except (ValueError, KeyError):
            pass
    return sorted(out, key=lambda x: -x["updated"])


def delete(sid):
    p = _file(sid)
    if p.exists():
        p.unlink()
