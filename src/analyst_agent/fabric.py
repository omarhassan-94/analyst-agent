"""Client for the Fabric IQ MCP server: sign-in, DAX execution and value search. Standard library only.

The access token stays in memory. Only the refresh token is saved, outside the project (~/.analyst-agent), readable by the owner only.
Delete that file to sign out."""
import base64, hashlib, http.server, json, pathlib, secrets, urllib.error, urllib.parse, urllib.request
import re, ssl, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MCP_URL = "https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq"
REDIRECT = "http://localhost:8765/callback"
SCOPE = "https://api.fabric.microsoft.com/.default offline_access"
REFRESH_FILE = pathlib.Path.home() / ".analyst-agent" / "refresh_token"  # outside the project, owner-only; delete to sign out
# python.org installs on macOS may have no CA list of their own; use the system one.
TLS = ssl.create_default_context()
if pathlib.Path("/etc/ssl/cert.pem").exists():
    TLS.load_verify_locations("/etc/ssl/cert.pem")


def env():
    pairs = (l.split("=", 1) for l in (ROOT / ".env").read_text().splitlines() if "=" in l)
    return {k.strip(): v.strip() for k, v in pairs}


def save_refresh(token):
    if token:
        REFRESH_FILE.parent.mkdir(mode=0o700, exist_ok=True)
        REFRESH_FILE.touch(mode=0o600)
        REFRESH_FILE.write_text(token)


def token(tenant, client):
    """Silent sign-in from the saved refresh token; falls back to the browser sign-in."""
    if REFRESH_FILE.exists():
        body = urllib.parse.urlencode({"client_id": client, "grant_type": "refresh_token", "scope": SCOPE,
                                       "refresh_token": REFRESH_FILE.read_text().strip()}).encode()
        try:
            url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
            with urllib.request.urlopen(url, body, timeout=60, context=TLS) as r:
                reply = json.load(r)
            save_refresh(reply.get("refresh_token"))
            return reply["access_token"]
        except urllib.error.HTTPError:
            print("Saved sign-in no longer works; signing in again.")
    return sign_in(tenant, client)


def sign_in(tenant, client):
    base = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0"
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    got = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            query = dict(urllib.parse.parse_qsl(url.query))
            if url.path == "/callback" and query.get("state") == state:
                got.update(query)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Done. You can close this window and return to the terminal.")

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 8765), Handler)
    print("\nOpen this link in a PRIVATE browser window and sign in as the Fabric user:\n")
    print(base + "/authorize?" + urllib.parse.urlencode({
        "client_id": client, "response_type": "code", "redirect_uri": REDIRECT, "scope": SCOPE,
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256", "prompt": "login"}))
    print("\nWaiting for sign-in...")
    while not got:
        server.handle_request()
    server.server_close()
    if "code" not in got:
        raise SystemExit(f"Sign-in failed: {got.get('error')}: {got.get('error_description')}")
    body = urllib.parse.urlencode({
        "client_id": client, "grant_type": "authorization_code", "code": got["code"],
        "redirect_uri": REDIRECT, "code_verifier": verifier, "scope": SCOPE}).encode()
    try:
        with urllib.request.urlopen(base + "/token", body, timeout=60, context=TLS) as r:
            reply = json.load(r)
        save_refresh(reply.get("refresh_token"))
        return reply["access_token"]
    except urllib.error.HTTPError as e:
        raise SystemExit("Token request failed: " + e.read().decode()[:800])


class MCP:
    def __init__(self, token):
        self.headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream"}
        self.n = 0

    def send(self, method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            self.n += 1
            msg["id"] = self.n
        request = urllib.request.Request(MCP_URL, json.dumps(msg).encode(), self.headers)
        with urllib.request.urlopen(request, timeout=180, context=TLS) as r:
            session = r.headers.get("Mcp-Session-Id")
            if session:
                self.headers["Mcp-Session-Id"] = session
            if notify:
                return None
            if "text/event-stream" in r.headers.get("Content-Type", ""):
                for line in r:
                    if line.startswith(b"data:"):
                        reply = json.loads(line[5:])
                        if reply.get("id") == self.n:
                            break
                else:
                    raise RuntimeError("No reply from server")
            else:
                reply = json.load(r)
        if "error" in reply:
            raise RuntimeError(json.dumps(reply["error"])[:800])
        return reply["result"]


def connect():
    """A ready MCP session, signed in with the saved refresh token (or the browser sign-in the first time)."""
    cfg = env()
    m = MCP(token(cfg["FABRIC_TENANT_ID"], cfg["CLIENT_ID"]))
    m.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "analyst-agent", "version": "0.1.0"}})
    m.send("notifications/initialized", notify=True)
    return m, cfg


def run_dax(dax, max_rows=200, dataset_key="DATASET_ID"):
    """Runs one DAX query (read-only) and returns the first result table as {"columns": [{"name"}], "rows": [[...]]}."""
    m, cfg = connect()
    r = m.send("tools/call", {"name": "ExecuteQuery", "arguments": {"artifactId": cfg[dataset_key], "daxQueries": [dax], "maxRows": max_rows}})
    t = " ".join(c.get("text", "") for c in r["content"] if c["type"] == "text")
    if r.get("isError"):
        raise ValueError(t[:500])
    d = json.JSONDecoder().raw_decode(t[t.find("{"):])[0]
    if "executionResult" not in d:
        raise ValueError(str(d)[:600])
    if isinstance(d["executionResult"], str):  # large result: a short preview in the text, the whole table as an embedded CSV
        import csv, io
        for c in r["content"]:
            if c["type"] == "resource":
                rows = list(csv.reader(io.StringIO(c["resource"]["text"])))
                return {"columns": [{"name": n} for n in rows[0]], "rows": rows[1:]}
        raise ValueError("large result without CSV: " + t[:300])
    return d["executionResult"]["tables"][0]


def value_search(terms, dataset_key, per_term=5):
    """Fabric IQ ValueSearch: real member values for each term. Returns {term: [{table, column, value}]}."""
    m, cfg = connect()
    r = m.send("tools/call", {"name": "ValueSearch", "arguments": {"artifactId": cfg[dataset_key], "searchTerms": list(terms)[:20]}})
    text = " ".join(c.get("text", "") for c in r["content"] if c["type"] == "text")
    if r.get("isError"):
        raise ValueError(text[:400])
    data = json.JSONDecoder().raw_decode(text[text.find("{"):])[0].get("Results", {})
    out = {}
    for term, hits in data.items():
        seen, rows = set(), []
        for h in hits:
            key = (h["Table"], h["Column"], h["Value"])
            if key in seen or len(str(h["Value"])) > 80:
                continue
            seen.add(key)
            rows.append({"table": h["Table"], "column": h["Column"], "value": h["Value"]})
            if len(rows) >= per_term:
                break
        out[term] = rows
    return out
