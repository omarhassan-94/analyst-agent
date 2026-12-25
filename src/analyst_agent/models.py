"""Chat client for any OpenAI-compatible endpoint (OpenRouter, a local vLLM / llama.cpp / Ollama server). Standard library only.

Environment (.env at the repo root is read automatically; real environment variables win):
  OPENROUTER_API_KEY   key for OpenRouter (the default provider)
  ANALYST_MODEL        analyst model id, change it to switch models
  ANALYST_BASE_URL     analyst endpoint (default: OpenRouter). Any OpenAI-compatible provider works.
  ANALYST_API_KEY      key for that endpoint (default: OPENROUTER_API_KEY)
  WRITER_BASE_URL      DAX writer endpoint (default: OpenRouter). Point it at the fine-tuned model's server.
  WRITER_MODEL         DAX writer model name (default: ANALYST_MODEL, which makes the writer a stand-in)
  WRITER_API_KEY       key for the writer endpoint (default: OPENROUTER_API_KEY; use any text for a local server)
  FALLBACK_WRITER_MODEL  optional model used when the main writer keeps failing
  FALLBACK_WRITER_BASE_URL / FALLBACK_WRITER_API_KEY  its endpoint and key (default: the analyst's)
"""
from __future__ import annotations

import json
import os
import pathlib
import ssl
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
OPENROUTER = "https://openrouter.ai/api/v1"


def load_env():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip())


load_env()


def ssl_context():
    """python.org builds on macOS ship without root certificates: use certifi or the system bundle."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        for f in ("/etc/ssl/cert.pem", "/opt/homebrew/etc/ca-certificates/cert.pem"):
            if os.path.exists(f):
                return ssl.create_default_context(cafile=f)
    return ssl.create_default_context()


class ChatError(RuntimeError):
    pass


class Chat:
    """One model on one endpoint. `usage` adds up the tokens used."""

    def __init__(self, model, base_url=OPENROUTER, api_key="", temperature=0.0, max_tokens=2500, timeout=180):
        self.model, self.base_url, self.api_key = model, base_url.rstrip("/"), api_key
        self.temperature, self.max_tokens, self.timeout = temperature, max_tokens, timeout
        self.usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}

    def __call__(self, messages):
        body = json.dumps({"model": self.model, "messages": messages, "temperature": self.temperature, "max_tokens": self.max_tokens}).encode()
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"})
        last = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout, context=ssl_context()) as r:
                    data = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}: {e.read().decode()[:300]}"
                if e.code not in (429, 500, 502, 503):
                    raise ChatError(last)
            except (urllib.error.URLError, TimeoutError) as e:
                last = str(e)
            time.sleep(2 * (attempt + 1))
        else:
            raise ChatError(last)
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError):
            raise ChatError(f"unexpected reply: {str(data)[:300]}")
        u = data.get("usage") or {}
        self.usage["calls"] += 1
        self.usage["prompt_tokens"] += u.get("prompt_tokens", 0)
        self.usage["completion_tokens"] += u.get("completion_tokens", 0)
        return text


def analyst_endpoint():
    """(base_url, api_key) of the analyst's provider: ANALYST_BASE_URL / ANALYST_API_KEY, defaulting to OpenRouter."""
    base = os.environ.get("ANALYST_BASE_URL") or OPENROUTER
    key = os.environ.get("ANALYST_API_KEY") or os.environ.get("OPENROUTER_API_KEY", "")
    return base, key


def analyst_chat():
    base, key = analyst_endpoint()
    model = os.environ.get("ANALYST_MODEL", "")
    if not key or not model:
        raise ChatError("Set ANALYST_MODEL and an API key (ANALYST_API_KEY, or OPENROUTER_API_KEY for OpenRouter) in .env.")
    return Chat(model, base, key, temperature=0.2, max_tokens=4000)


def writer_chat():
    model = os.environ.get("WRITER_MODEL") or os.environ.get("ANALYST_MODEL", "")
    a_base, a_key = analyst_endpoint()
    base = os.environ.get("WRITER_BASE_URL") or a_base
    key = os.environ.get("WRITER_API_KEY") or a_key or "x"
    if not model:
        raise ChatError("Set WRITER_MODEL (or ANALYST_MODEL) in .env.")
    return Chat(model, base, key)


def fallback_writer_chat():
    model = os.environ.get("FALLBACK_WRITER_MODEL", "")
    a_base, a_key = analyst_endpoint()
    base = os.environ.get("FALLBACK_WRITER_BASE_URL") or a_base
    key = os.environ.get("FALLBACK_WRITER_API_KEY") or a_key
    return Chat(model, base, key) if model and key else None
