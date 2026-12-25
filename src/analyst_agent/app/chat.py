"""Local chat page for the Pydantic AI analyst (needs the project's .venv).

    PYTHONPATH=src .venv/bin/python -m analyst_agent.app.chat      # then open http://127.0.0.1:8765

Shows both agents working live: what the analyst reads, the plan (approve before anything runs), the DAX writer typing its query,
each retry with the engine error, the calculations, and the answer. A picker switches between the data domains."""
from __future__ import annotations

import json
import pathlib
import queue
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .. import models
from . import knowledge, memory, run as R, store

APP_NAME = "Tandem"   # shown in the page title, sidebar and welcome screen; change it here
TAGLINE = "Ask your data anything"
SESSIONS = {}
LOCK = threading.Lock()


class Chat:
    def __init__(self, domain, sid=""):
        self.sid = sid
        self.title = ""
        self.created = time.time()
        self.turns = []         # [{question, events}] saved to disk after every turn
        self.session = R.Session(domain=domain)
        self.inbox = queue.Queue()
        self.busy = False
        self.subs = []          # one queue per open page, so every page sees every event
        self.log = []           # events of the current turn, replayed to a page that connects mid-turn
        self.turn_text = ""
        self.lock = threading.Lock()

    def publish(self, ev):
        with self.lock:
            self.log.append(ev)
            if self.turns and ev.get("type") not in store.SKIP:
                self.turns[-1]["events"].append(ev)
            subs = list(self.subs)
        for q in subs:
            q.put(ev)

    def subscribe(self):
        q = queue.Queue()
        with self.lock:
            self.subs.append(q)
            snapshot = list(self.log) if self.busy else []
        return q, snapshot

    def unsubscribe(self, q):
        with self.lock:
            if q in self.subs:
                self.subs.remove(q)

    def wait_reply(self):
        try:
            return self.inbox.get(timeout=1800)
        except queue.Empty:
            return None


def get(sid):
    with LOCK:
        if sid not in SESSIONS:
            c = Chat(None, sid)
            doc = store.load(sid)
            if doc:
                c.title, c.created, c.turns = doc["title"], doc["created"], doc["turns"]
                c.session.domain, c.session.results, c.session.history = doc["domain"], doc["results"], doc["history"]
            SESSIONS[sid] = c
        return SESSIONS[sid]


def work(chat, text):
    while not chat.inbox.empty():
        chat.inbox.get_nowait()
    with chat.lock:
        chat.log, chat.turn_text, chat.busy = [], text, True
        chat.turns.append({"question": text, "events": []})
        chat.title = chat.title or text[:70]
    try:
        R.run_turn_sync(chat.session, text, emit=chat.publish, approve=lambda plan: chat.wait_reply(), ask=lambda q: chat.wait_reply())
    except Exception as e:
        chat.publish({"type": "error", "text": f"{type(e).__name__}: {str(e)[:600]}"})
    finally:
        chat.busy = False
        chat.publish({"type": "done"})
        try:
            store.save(chat.sid, chat)
        except Exception as e:
            print("could not save session:", e, flush=True)


EXAMPLES = {
    "adventureworks": ["Top 10 products by sales in fiscal year 2019", "Show customer retention by first-order month as a cohort heatmap",
                       "Which country has the highest orders per customer?", "What share of customers order again within 90 days of their first order?"],
    "contoso": ["Plot monthly sales for 2013 by channel as a line chart", "Top 5 product categories by sales in 2012 and their share",
                "Which promotion gave away the most discount, and what was its discount rate?", "How did online sales change from 2012 to 2013 by category?"],
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            self._send(200, PAGE.replace("__APP_NAME__", APP_NAME).replace("__TAGLINE__", TAGLINE).encode(), "text/html; charset=utf-8")
        elif self.path == "/static/plotly.min.js":
            self._send(200 if PLOTLY_FILE.exists() else 404, PLOTLY_FILE.read_bytes() if PLOTLY_FILE.exists() else b"", "application/javascript")
        elif self.path == "/api/domains":
            self._send(200, [{"name": d.name, "title": d.title, "blurb": d.blurb, "examples": EXAMPLES[d.name]} for d in knowledge.DOMAINS.values()])
        elif self.path == "/api/sessions":
            live = {sid: c for sid, c in SESSIONS.items() if c.turns}
            rows = {r["sid"]: r for r in store.listing()}
            for sid, c in live.items():   # a turn still running has not been saved yet
                rows[sid] = {"sid": sid, "title": c.title, "domain": c.session.domain, "updated": time.time() if c.busy else rows.get(sid, {}).get("updated", c.created),
                             "turns": len(c.turns)}
            self._send(200, sorted(rows.values(), key=lambda r: -r["updated"]))
        elif self.path.startswith("/api/history"):
            c = get(self.path.split("sid=")[-1])
            self._send(200, {"turns": c.turns, "domain": c.session.domain, "busy": c.busy})
        elif self.path == "/api/memory":
            self._send(200, {"lessons": memory.lessons(), "solved": [{"id": r["id"], "question": r["question"], "domain": r["domain"], "created": r["created"]} for r in memory.solved()]})
        elif self.path.startswith("/api/stream"):
            chat = get(self.path.split("sid=")[-1])
            q, snapshot = chat.subscribe()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            write = lambda ev: self.wfile.write(("data: " + json.dumps(ev, default=str) + "\n\n").encode())
            try:
                write({"type": "hello", "busy": chat.busy, "domain": chat.session.domain, "turn_text": chat.turn_text})
                for ev in snapshot:
                    write(ev)
                self.wfile.flush()
                while True:
                    try:
                        write(q.get(timeout=15))
                    except queue.Empty:
                        self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                chat.unsubscribe(q)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        chat = get(data.get("sid", ""))
        text = (data.get("text") or "").strip()
        if self.path == "/api/send":
            if chat.busy:
                return self._send(409, {"error": "The agent is still working on the previous message."})
            if not text:
                return self._send(400, {"error": "empty message"})
            threading.Thread(target=work, args=(chat, text), daemon=True).start()
            self._send(200, {"ok": True})
        elif self.path == "/api/reply":
            chat.inbox.put(text)
            chat.publish({"type": "resolved", "text": text})
            self._send(200, {"ok": True})
        elif self.path == "/api/session/delete":
            sid = data.get("sid", "")
            with LOCK:
                if sid in SESSIONS and not SESSIONS[sid].busy:
                    del SESSIONS[sid]
            store.delete(sid)
            self._send(200, {"ok": True})
        elif self.path == "/api/memory/delete":
            memory.delete_lesson(data.get("id", ""))
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})


PLOTLY_VERSION = "2.35.2"
PLOTLY_FILE = pathlib.Path(__file__).parent / "static" / "plotly.min.js"


def ensure_plotly():
    """Charts are drawn by Plotly.js (MIT licence). It is not stored in the repository: fetched once, then served locally."""
    if PLOTLY_FILE.exists():
        return
    import urllib.request
    PLOTLY_FILE.parent.mkdir(exist_ok=True)
    print(f"Downloading Plotly.js {PLOTLY_VERSION} (one time)...", flush=True)
    try:
        urllib.request.urlretrieve(f"https://cdn.plot.ly/plotly-{PLOTLY_VERSION}.min.js", PLOTLY_FILE)
    except OSError as e:
        print(f"Could not download Plotly.js ({e}); charts will show a notice instead.", flush=True)


def main():
    ensure_plotly()
    R.get_agent()  # fail early if the analyst's key or model is missing
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Analyst chat on http://127.0.0.1:{port}  (analyst={models.analyst_chat().model}, writer={models.writer_chat().model})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__APP_NAME__</title><link rel="icon" href="data:image/svg+xml,%3Csvg viewBox='0 0 40 40' width='64' height='64' aria-hidden='true'%3E%3Cdefs%3E%3ClinearGradient id='g1' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%236366f1'/%3E%3Cstop offset='1' stop-color='%234338ca'/%3E%3C/linearGradient%3E%3ClinearGradient id='g2' x1='0' y1='1' x2='1' y2='0'%3E%3Cstop offset='0' stop-color='%2306b6d4'/%3E%3Cstop offset='1' stop-color='%2322d3ee'/%3E%3C/linearGradient%3E%3C/defs%3E%3Ccircle cx='15' cy='20' r='11' fill='url(%23g1)'/%3E%3Ccircle cx='25' cy='20' r='11' fill='url(%23g2)' fill-opacity='.85'/%3E%3Cpath d='M20 11.4a11 11 0 0 1 0 17.2 11 11 0 0 1 0-17.2z' fill='%23fff' fill-opacity='.92'/%3E%3C/svg%3E">
<style>
:root{color-scheme:light;--bg:#ffffff;--soft:#f6f7fc;--ink:#1b1f3b;--mute:#6b7090;--line:#e4e6f1;--accent:#4f46e5;--accent2:#06b6d4;--accent-soft:#eef0ff;--teal-soft:#e6f8fb;
--grad:linear-gradient(135deg,#4f46e5,#06b6d4);--ok:#15803d;--bad:#dc2626;--warn:#b45309;--mono:ui-monospace,SFMono-Regular,Menlo,monospace;--shadow:0 1px 2px rgba(27,31,59,.05),0 4px 14px rgba(27,31,59,.05)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;display:flex;flex-direction:column;height:100vh}
header{padding:10px 28px;display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:53px}
.right{display:flex;gap:14px;align-items:center;color:var(--mute);font-size:13px}
.pill{display:inline-flex;align-items:center;gap:7px;background:var(--accent-soft);color:var(--accent);padding:4px 12px;border-radius:99px;font-weight:600;font-size:13px}
.pill i{width:8px;height:8px;border-radius:50%;background:var(--grad);display:inline-block}
#log{flex:1;overflow-y:auto}.col{max-width:820px;margin:0 auto;padding:12px 20px 48px}
.hero{text-align:center;margin:5vh 0 8px}.hero .mark{display:flex;justify-content:center;margin-bottom:14px;filter:drop-shadow(0 6px 14px rgba(79,70,229,.25))}
.hero h1{font-size:32px;margin:0 0 8px;letter-spacing:-.03em;font-weight:750;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p.sub{margin:0 auto;color:var(--mute);max-width:560px}
.dsgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:30px;text-align:left}
.ds{border:1px solid var(--line);border-radius:14px;padding:16px 18px;background:var(--bg);box-shadow:var(--shadow);border-top:3px solid var(--accent)}.ds.b{border-top-color:var(--accent2)}
.ds h3{margin:0 0 2px;font-size:15px}.ds p{margin:0 0 10px;color:var(--mute);font-size:13px;line-height:1.45}
.ds .chip{display:block;margin:6px 0 0;border-radius:10px;padding:7px 11px;background:var(--soft);border:1px solid transparent;color:var(--ink);font-size:13px;line-height:1.4}
.ds .chip:hover{background:var(--accent-soft);border-color:#c7cbff;color:var(--accent)}.ds.b .chip:hover{background:var(--teal-soft);border-color:#a5e6f0;color:#0e7490}
.user{background:var(--accent-soft);border-radius:16px 16px 4px 16px;padding:10px 16px;margin:26px 0 12px 16%;color:#25276b}
.proc{border:1px solid var(--line);border-radius:10px;margin:8px 0;background:var(--bg)}
.proc>summary{cursor:pointer;padding:8px 12px;color:var(--mute);font-size:13px;list-style:none}
.proc>summary::before{content:"\25B8  "}.proc[open]>summary::before{content:"\25BE  "}
.proc .body{padding:2px 12px 10px;border-top:1px solid var(--line)}
.chartcard{border:1px solid var(--line);border-radius:14px;padding:10px 10px 2px;margin:12px 0;background:#fff;box-shadow:var(--shadow)}.chartcard .meta{padding:0 8px 8px}
.feed{margin:6px 0}.live{color:var(--mute);font-size:13px;padding:6px 2px}.dots::after{content:"";animation:d 1.2s steps(4) infinite}@keyframes d{0%{content:""}25%{content:"."}50%{content:".."}75%{content:"..."}}
.plan.done{border-left-color:var(--ok)}.plan.changed{border-left-color:var(--warn)}.askc.done{border-left-color:var(--ok)}
.user.a{margin-top:10px;margin-bottom:10px}
.step{display:flex;gap:10px;padding:4px 0;font-size:13.5px;color:var(--mute);align-items:flex-start}.step .ic{width:22px;height:22px;border-radius:7px;background:var(--soft);display:flex;align-items:center;justify-content:center;flex:none;font-size:12px;margin-top:1px}
.step b{color:var(--ink);font-weight:600}
.wr{border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:10px;margin:10px 0;background:var(--soft);overflow:hidden}
.wr .h{display:flex;justify-content:space-between;padding:7px 12px;font-size:12.5px;color:var(--mute);border-bottom:1px solid var(--line);background:var(--bg)}
.wr pre{margin:0;padding:12px;font:12.5px/1.55 var(--mono);white-space:pre-wrap;word-break:break-word;color:var(--ink);max-height:260px;overflow:auto}
.wr .f{padding:6px 12px;font-size:12.5px;border-top:1px solid var(--line);background:var(--bg)}
.ok{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}
.cur::after{content:"\258B";color:var(--accent);animation:b 1s steps(2) infinite}@keyframes b{50%{opacity:0}}
.card{border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin:12px 0;background:var(--bg);box-shadow:var(--shadow)}
.card h4{margin:0 0 6px;font-size:11.5px;text-transform:uppercase;letter-spacing:.07em;color:var(--mute)}
.plan{border-left:4px solid var(--accent);background:linear-gradient(90deg,#f7f7ff,#fff 40%)}.askc{border-left:4px solid var(--warn)}.errc{border-left:4px solid var(--bad)}
.answer{border:1px solid var(--line);border-radius:16px;padding:20px 24px;margin:14px 0;box-shadow:var(--shadow);position:relative;overflow:hidden}
.answer::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--grad)}
.answer p{margin:8px 0}.answer .assump{margin-top:14px;padding-top:12px;border-top:1px solid var(--line);color:var(--mute);font-size:13.5px}
ul{margin:4px 0 8px 20px;padding:0}
table{border-collapse:collapse;margin:12px 0;font-size:13.5px;display:block;overflow-x:auto;max-width:100%}th,td{border-bottom:1px solid var(--line);padding:7px 14px;text-align:left;white-space:nowrap}th{color:var(--accent);font-weight:650;background:var(--accent-soft);font-size:12.5px}td.n{text-align:right;font-variant-numeric:tabular-nums}th:first-child{border-radius:8px 0 0 8px}th:last-child{border-radius:0 8px 8px 0}
.meta{color:var(--mute);font-size:12.5px;margin-top:6px}
.row{display:flex;gap:8px;margin-top:10px;align-items:center}
button{padding:8px 16px;border-radius:10px;border:0;background:var(--grad);color:#fff;font:inherit;font-size:14px;font-weight:600;cursor:pointer;box-shadow:0 2px 8px rgba(79,70,229,.28)}button:hover{filter:brightness(1.06)}button:disabled{opacity:.45;cursor:default;box-shadow:none}
details.sub{margin:4px 0;font-size:13px}details.sub>summary{cursor:pointer;color:var(--mute)}details.sub pre{background:var(--soft);border:1px solid var(--line);padding:9px;border-radius:8px;font:12px/1.45 var(--mono);overflow:auto;margin:6px 0}
#side{position:fixed;left:0;top:0;bottom:0;width:270px;background:var(--soft);border-right:1px solid var(--line);overflow-y:auto;padding:16px 12px;font-size:13.5px}
header,#log,footer{margin-left:270px}
.brand{display:flex;align-items:center;gap:10px;padding:2px 6px 14px}.brand b{font-size:19px;letter-spacing:-.03em;font-weight:750}.brand small{display:block;color:var(--mute);font-size:11.5px;margin-top:-3px;font-weight:400}
#side h5{margin:18px 6px 6px;font-size:11px;text-transform:uppercase;letter-spacing:.07em;color:var(--mute)}
#side .newbtn{width:100%;padding:9px}
.sess{display:flex;align-items:center;gap:6px;padding:8px 10px;border-radius:10px;cursor:pointer;color:var(--ink)}.sess:hover{background:#eceefa}.sess.on{background:var(--accent-soft);box-shadow:inset 3px 0 0 var(--accent)}
.sess .t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.sess small{display:block;color:var(--mute);font-size:11.5px}
.sess .x,.les .x{visibility:hidden;color:var(--mute);cursor:pointer;padding:0 4px}.sess:hover .x,.les:hover .x{visibility:visible}.x:hover{color:var(--bad)}
.les{display:flex;gap:6px;padding:6px 8px;font-size:12.5px;line-height:1.4;color:var(--ink);border-radius:8px}.les:hover{background:#eceefa}.les .tag{color:var(--accent);font-size:11px;font-weight:600}
footer{padding:14px 20px 18px;background:var(--bg)}
.chips{max-width:820px;margin:0 auto}
.chip{cursor:pointer}
.in{max-width:820px;margin:0 auto;display:flex;gap:10px;align-items:center;border:1px solid var(--line);border-radius:16px;padding:6px 6px 6px 16px;box-shadow:var(--shadow);background:var(--bg)}.in:focus-within{border-color:#a5a8f5;box-shadow:0 0 0 4px rgba(79,70,229,.12)}
#box{flex:1;padding:8px 0;border:0;outline:0;font:inherit;background:transparent;color:var(--ink)}
</style></head><body>
<header><span class="pill"><i></i><span id="dom">Dataset chosen from your question</span></span><div class="right"><a href="#" id="new" style="color:var(--accent);text-decoration:none;font-weight:600">New chat</a></div></header>
<div id="side"><div class="brand"><svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true"><defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6366f1"/><stop offset="1" stop-color="#4338ca"/></linearGradient><linearGradient id="g2" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#06b6d4"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs><circle cx="15" cy="20" r="11" fill="url(#g1)"/><circle cx="25" cy="20" r="11" fill="url(#g2)" fill-opacity=".85"/><path d="M20 11.4a11 11 0 0 1 0 17.2 11 11 0 0 1 0-17.2z" fill="#fff" fill-opacity=".92"/></svg><div><b>__APP_NAME__</b><small>__TAGLINE__</small></div></div><button class="newbtn" id="newbtn">+ New chat</button><h5>Chats</h5><div id="sessions"></div><h5>Memory (shared by all chats)</h5><div id="mem"></div></div>
<div id="log"><div class="col" id="col"></div></div>
<footer><div class="chips" id="chips"></div><div class="in"><input id="box" autocomplete="off"><button id="send">Send</button></div></footer>
<script src="/static/plotly.min.js"></script>
<script>
let sid=new URLSearchParams(location.search).get('sid')||localStorage.sid||(localStorage.sid=Math.random().toString(36).slice(2));let replaying=false;
const col=document.getElementById('col'),log=document.getElementById('log'),box=document.getElementById('box'),sendBtn=document.getElementById('send'),dom=document.getElementById('dom');
const $=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!==undefined)e.innerHTML=h;return e};
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function md(s){const lines=esc(s).split('\n');let out='',i=0;const inl=t=>t.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>');
  while(i<lines.length){const l=lines[i];
    if(/^\s*\|.*\|\s*$/.test(l)&&i+1<lines.length&&/^\s*\|[\s:\-|]+\|\s*$/.test(lines[i+1])){const row=x=>x.trim().replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
      const al=row(lines[i+1]).map(c=>/^:?-+:$/.test(c)?'n':'');out+='<table><tr>'+row(l).map(c=>'<th>'+inl(c)+'</th>').join('')+'</tr>';i+=2;
      while(i<lines.length&&/^\s*\|.*\|\s*$/.test(lines[i])){out+='<tr>'+row(lines[i]).map((c,k)=>'<td class="'+(al[k]||(/^[\s$\-+]?[\d,.]+[%MKB]?$/.test(c.replace(/\*/g,''))?'n':''))+'">'+inl(c)+'</td>').join('')+'</tr>';i++}out+='</table>';continue}
    if(/^\s*[-*] /.test(l)){out+='<ul>';while(i<lines.length&&/^\s*[-*] /.test(lines[i])){out+='<li>'+inl(lines[i].replace(/^\s*[-*] /,''))+'</li>';i++}out+='</ul>';continue}
    if(l.trim()!=='')out+='<p>'+inl(l)+'</p>';i++}return out}
const fmt=v=>typeof v==='number'?(Math.abs(v)>=1000?v.toLocaleString(undefined,{maximumFractionDigits:2}):String(Math.round(v*10000)/10000)):esc(v);
function table(cols,rows){return '<table><tr>'+cols.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(v=>'<td class="'+(typeof v==='number'?'n':'')+'">'+fmt(v)+'</td>').join('')+'</tr>').join('')+'</table>'}
const scroll=()=>{log.scrollTop=log.scrollHeight};
let domains=[],busy=false,pending=null,turn=null,steps=0,wr={},lastEvt=Date.now();
function setBusy(b){busy=b;const lock=b&&!pending;sendBtn.disabled=lock;box.disabled=lock;
  box.placeholder=pending?(pending.kind==='plan'?'Type a change to the plan, or press Approve':'Type your answer to the analyst'):'Ask a business question...';
  document.querySelectorAll('.chip').forEach(c=>c.style.opacity=b?.4:1);if(!lock)box.focus()}
function setDomain(name){const d=domains.find(x=>x.name===name);dom.textContent=d?d.title:'Dataset chosen from your question'}
function hero(){col.innerHTML=`<div class="hero"><div class="mark"><svg viewBox="0 0 40 40" width="64" height="64" aria-hidden="true"><defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6366f1"/><stop offset="1" stop-color="#4338ca"/></linearGradient><linearGradient id="g2" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#06b6d4"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs><circle cx="15" cy="20" r="11" fill="url(#g1)"/><circle cx="25" cy="20" r="11" fill="url(#g2)" fill-opacity=".85"/><path d="M20 11.4a11 11 0 0 1 0 17.2 11 11 0 0 1 0-17.2z" fill="#fff" fill-opacity=".92"/></svg></div><h1>__APP_NAME__</h1><p class="sub">__TAGLINE__. Two agents work together: an analyst that plans and checks, and a DAX writer that queries your data.</p>
  <div class="dsgrid">${domains.map((d,k)=>`<div class="ds ${k%2?'b':''}"><h3>${esc(d.title)}</h3><p>${esc(d.blurb)}</p>${d.examples.slice(0,3).map(q=>'<span class="chip" data-q="'+esc(q).replace(/"/g,'&quot;')+'">'+esc(q)+'</span>').join('')}</div>`).join('')}</div></div>`;
  col.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{if(!busy)send(c.dataset.q)});document.getElementById('chips').innerHTML=''}
function newTurn(text){const h=col.querySelector('.hero');if(h)h.remove();col.appendChild($('div','user q',esc(text)));
  const feed=$('div','feed'),live=$('div','live','<span class="dots"></span> Working');feed.appendChild(live);col.appendChild(feed);
  turn={body:feed,live};steps=0;wr={};scroll()}
function add(el){turn.body.insertBefore(el,turn.live);return el}
function step(ic,html){steps++;add($('div','step',`<span class="ic">${ic}</span><span>${html}</span>`));scroll()}
function markResolved(c,text){c.querySelectorAll('button').forEach(b=>b.disabled=true);const plan=c.classList.contains('plan');
  if(plan){const ok=(text||'').trim().toLowerCase()==='approve';c.classList.add(ok?'done':'changed');c.querySelector('h4').textContent=ok?'Plan \u00b7 approved':'Plan \u00b7 changed';
    const row=c.querySelector('.row');if(row)row.innerHTML=ok?'<span class="ok"><b>&#10003; Approved</b></span>':'<span class="warn"><b>You changed the plan:</b> '+esc(text)+'</span>'}
  else{c.classList.add('done');const m=c.querySelector('.meta');if(m)m.innerHTML='<span class="ok"><b>&#10003; Answered:</b></span> '+esc(text)}}
function reply(text,card){fetch('/api/reply',{method:'POST',body:JSON.stringify({sid,text})});markResolved(card,text)}
function wrBlock(ev){const k=ev.name+'#'+ev.attempt;if(wr[k])return wr[k];
  const label=ev.attempt===1?'DAX writer':(ev.writer==='fallback'?'Fallback model':'DAX writer, retry (engine error sent back)');
  const el=$('div','wr',`<div class="h"><span>${esc(label)} &middot; ${esc(ev.name)}</span><span class="st">writing...</span></div><pre class="cur"></pre><div class="f" style="display:none"></div>`);
  add(el);wr[k]={el,pre:el.querySelector('pre'),st:el.querySelector('.st'),f:el.querySelector('.f')};scroll();return wr[k]}
function onEvent(ev){
  lastEvt=Date.now();
  if(ev.type==='hello'){setDomain(ev.domain);
    if(ev.busy){const us=col.querySelectorAll('.user.q');if(us.length){let n=us[us.length-1];while(n){const nx=n.nextSibling;n.remove();n=nx}}
      turn=null;pending=null;newTurn(ev.turn_text);setBusy(true)}
    else if(busy||pending){pending=null;setBusy(false)}
    return}
  if(ev.type==='resolved'){if(pending){markResolved(pending.card,ev.text);pending=null}setBusy(true);return}
  if(ev.type==='done'){if(turn&&turn.live)turn.live.remove();pending=null;setBusy(false);if(!replaying)refreshSessions();return}
  if(!turn&&ev.type!=='domain'&&ev.type!=='error')return;
  switch(ev.type){
  case 'memory':step('&#129504;','Remembers similar questions answered before: '+ev.items.map(esc).join('; '));break;
  case 'learned':step('&#129504;','<b>Learned for next time:</b> '+esc(ev.lesson));refreshMemory();break;
  case 'domain':setDomain(ev.domain);if(turn)step('&#8644;',`Switched to <b>${esc(ev.title)}</b>: ${esc(ev.reason||'')}`);break;
  case 'knowledge':step('&#128214;',ev.action==='read'?`Reads <b>${esc(ev.path.split('/').slice(-2).join('/'))}</b>`:ev.action==='search_schema'?`Searches the schema for <b>${esc(ev.path)}</b>`:`Looks up values <b>${esc(ev.path)}</b>`);break;
  case 'analyst_text':step('&#128172;',esc(ev.text.slice(0,300)));break;
  case 'analyst_thinking':add($('details','sub',`<summary>Analyst reasoning</summary><pre>${esc(ev.text)}</pre>`));break;
  case 'plan':{const p=ev.plan;const c=$('div','card plan',`<h4>Plan &middot; approve before anything runs</h4><p style="margin:4px 0"><b>${esc(p.interpretation)}</b></p>${p.steps.length?'<ul>'+p.steps.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul>':''}${p.scope?'<p style="margin:4px 0"><b>Scope</b> '+esc(p.scope)+'</p>':''}${p.assumptions.length?'<p style="margin:6px 0 2px"><b>Assumptions</b></p><ul>'+p.assumptions.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul>':''}<div class="row"><button>Approve</button><span class="meta" style="margin:0">or type a change below, e.g. "use fiscal year"</span></div>`);
    c.querySelector('button').onclick=()=>{pending=null;reply('approve',c);setBusy(true)};pending={card:c,kind:'plan'};add(c);setBusy(true);scroll();break}
  case 'ask':{const c=$('div','card askc',`<h4>A question from the analyst</h4><p style="margin:4px 0">${esc(ev.question)}</p><div class="meta">Type your answer in the box below.</div>`);pending={card:c,kind:'ask'};add(c);setBusy(true);scroll();break}
  case 'handoff':{const h=ev.handoff;add($('details','sub',`<summary>&#10145; Brief to the DAX writer: <b>${esc(ev.step)}</b> (${esc(ev.name)})</summary><pre>${esc(JSON.stringify(h,null,1))}</pre>`));break}
  case 'writer_start':wrBlock(ev);break;
  case 'writer_delta':{const b=wrBlock(ev);b.pre.textContent+=ev.text;b.pre.scrollTop=b.pre.scrollHeight;break}
  case 'writer_dax':{const b=wrBlock(ev);b.pre.textContent=ev.dax;b.st.textContent='running in the model...';break}
  case 'attempt':{const b=wrBlock(ev);b.pre.classList.remove('cur');if(ev.dax)b.pre.textContent=ev.dax;
    b.st.innerHTML=ev.status==='ok'?'<span class="ok">&#10003; ran</span>':'<span class="bad">&#10007; '+(ev.status==='empty'?'no rows':'engine error')+'</span>';
    b.f.style.display='block';b.f.innerHTML=ev.status==='ok'?`<span class="ok">${ev.rows} rows returned</span>`:`<span class="${ev.status==='empty'?'warn':'bad'}">${esc(ev.error)}</span>`;scroll();break}
  case 'query':if(ev.columns&&ev.columns.length){add($('details','sub',`<summary>${esc(ev.name)} result &middot; ${ev.row_count} rows</summary>${table(ev.columns,ev.rows.slice(0,10))}${ev.row_count>10?'<div class="meta">first 10 of '+ev.row_count+'</div>':''}`))}
    else step('&#10007;',`<span class="bad">${esc(ev.name)} failed after ${ev.attempts} attempts</span>: ${esc(ev.error||'')}`);break;
  case 'chart':{const c=$('div','chartcard','<div class="plot"></div><div class="meta">Chart: '+esc(ev.summary)+' &middot; hover for values, drag to zoom, double-click to reset</div>');add(c);
    if(typeof Plotly==='undefined'){c.querySelector('.plot').innerHTML='<div class="meta">The chart library did not load.</div>'}
    else Plotly.newPlot(c.querySelector('.plot'),ev.figure.data,Object.assign({colorway:['#4f46e5','#06b6d4','#f59e0b','#ec4899','#10b981','#8b5cf6','#f97316'],font:{family:'Inter,-apple-system,Segoe UI,sans-serif',color:'#1b1f3b'}},ev.figure.layout),{displaylogo:false,responsive:true,modeBarButtonsToRemove:['lasso2d','select2d','autoScale2d']});break}
  case 'python':add($('details','sub',`<summary>&#128295; Calculation in Python</summary><pre>${esc(ev.code)}</pre><pre>${esc(ev.output)}</pre>`));break;
  case 'answer':{turn.live.remove();
    const a=$('div','answer',md(ev.text)+(ev.assumptions&&ev.assumptions.length?'<div class="assump"><b>Assumptions</b><ul>'+ev.assumptions.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul></div>':'')+`<div class="meta">${ev.queries} queries &middot; ${ev.seconds}s &middot; analyst ${esc(ev.analyst_model)} &middot; writer ${esc(ev.writer_model)}</div>`);col.appendChild(a);break}
  case 'error':if(turn&&turn.live)turn.live.remove();col.appendChild($('div','card errc','<h4>Error</h4>'+esc(ev.text)));break}
  scroll()}
setInterval(()=>{if(busy&&!pending&&Date.now()-lastEvt>120000){lastEvt=Date.now();connect()}},15000);
let es=null;function connect(){if(es)es.close();es=new EventSource('/api/stream?sid='+sid);es.onmessage=m=>onEvent(JSON.parse(m.data))}
async function send(text){text=(text||box.value).trim();if(!text)return;
  if(pending){const p=pending;pending=null;box.value='';add($('div','user a',esc(text)));reply(text,p.card);setBusy(true);return}
  if(busy)return;box.value='';newTurn(text);setBusy(true);
  const r=await fetch('/api/send',{method:'POST',body:JSON.stringify({sid,text})});
  if(!r.ok){col.appendChild($('div','card errc',esc((await r.json()).error)));setBusy(false)}else refreshSessions()}
sendBtn.onclick=()=>send();box.onkeydown=e=>{if(e.key==='Enter')send()};
function ago(t){const m=Math.round((Date.now()/1000-t)/60);return m<1?'just now':m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago'}
async function refreshSessions(){const r=await (await fetch('/api/sessions')).json();const el=document.getElementById('sessions');el.innerHTML='';
  if(!r.length)el.innerHTML='<div class="meta" style="margin:4px 8px">No saved chats yet.</div>';
  r.forEach(x=>{const d=domains.find(q=>q.name===x.domain);const e=$('div','sess'+(x.sid===sid?' on':''),`<div class="t">${esc(x.title||'(empty)')}<small>${d?esc(d.title)+' &middot; ':''}${x.turns} question${x.turns==1?'':'s'} &middot; ${ago(x.updated)}</small></div><span class="x" title="Delete this chat">&#10005;</span>`);
    e.onclick=()=>{if(x.sid!==sid)openSession(x.sid)};
    e.querySelector('.x').onclick=async ev=>{ev.stopPropagation();if(!confirm('Delete this chat?'))return;await fetch('/api/session/delete',{method:'POST',body:JSON.stringify({sid:x.sid})});if(x.sid===sid)newChat();else refreshSessions()};
    el.appendChild(e)})}
async function refreshMemory(){const m=await (await fetch('/api/memory')).json();const el=document.getElementById('mem');
  el.innerHTML=`<div class="meta" style="margin:0 8px 4px">${m.lessons.length} lesson${m.lessons.length==1?'':'s'} learned from mistakes &middot; ${m.solved.length} solved question${m.solved.length==1?'':'s'} remembered</div>`;
  m.lessons.slice().reverse().forEach(l=>{const e=$('div','les',`<div style="flex:1"><span class="tag">${esc(l.domain)} &middot; ${l.source==='auto'?'learned automatically':'saved by the analyst'}</span><br>${esc(l.text)}</div><span class="x" title="Forget this lesson">&#10005;</span>`);
    e.querySelector('.x').onclick=async()=>{await fetch('/api/memory/delete',{method:'POST',body:JSON.stringify({id:l.id})});refreshMemory()};el.appendChild(e)})}
function resetView(){turn=null;pending=null;steps=0;wr={};col.innerHTML='';box.value=''}
async function openSession(id){sid=id;localStorage.sid=id;if(es){es.close();es=null}resetView();
  const h=await (await fetch('/api/history?sid='+id)).json();setDomain(h.domain);
  if(!h.turns.length)hero();
  else{replaying=true;try{h.turns.forEach(t=>{newTurn(t.question);t.events.forEach(onEvent)})}finally{replaying=false}
    if(!h.busy){if(turn&&turn.live)turn.live.remove();pending=null;setBusy(false)}}
  connect();refreshSessions();scroll()}
function newChat(){sid=Math.random().toString(36).slice(2);localStorage.sid=sid;if(es){es.close();es=null}resetView();setDomain(null);hero();setBusy(false);connect();refreshSessions()}
document.getElementById('newbtn').onclick=()=>{if(!busy)newChat()};document.getElementById('new').onclick=e=>{e.preventDefault();if(!busy)newChat()};
fetch('/api/domains').then(r=>r.json()).then(d=>{domains=d;refreshMemory();openSession(sid)});
</script></body></html>
"""

if __name__ == "__main__":
    main()
