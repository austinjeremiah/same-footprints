"""Cached Ollama client.

Every call is keyed on (model, messages, options, seed) and stored in sqlite, so
a rerun with a warm cache makes zero model calls. That is what lets judges
reproduce every number for free, and it is why prompts, tools and options must
be frozen after the pilot: any change to them invalidates the cache by design.
"""
import hashlib
import json
import sqlite3
import time

import httpx

from .config import CACHE_DB, OLLAMA_URL

_db = sqlite3.connect(CACHE_DB, check_same_thread=False)
_db.execute("CREATE TABLE IF NOT EXISTS c "
            "(k TEXT PRIMARY KEY, v TEXT, secs REAL, model TEXT, ts TEXT)")
_db.commit()

# Set to True to prove the analysis needs no model calls: any cache miss raises.
CACHE_ONLY = False


def _key(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def chat(model: str, messages: list, *, tools: list | None = None, seed: int = 0,
         temperature: float = 0.8, num_ctx: int = 4096,
         max_tokens: int = 900) -> dict:
    """Returns {'content': str, 'tool_calls': list, 'secs': float, 'cached': bool}."""
    payload = {"model": model, "messages": messages, "stream": False,
               "options": {"temperature": temperature, "seed": seed,
                           "num_ctx": num_ctx, "num_predict": max_tokens}}
    if tools:
        payload["tools"] = [{"type": "function", "function": t} for t in tools]
    k = _key(payload)
    row = _db.execute("SELECT v, secs FROM c WHERE k=?", (k,)).fetchone()
    if row:
        out = json.loads(row[0])
        out.update(secs=row[1], cached=True)
        return out
    if CACHE_ONLY:
        raise RuntimeError(f"Cache miss with CACHE_ONLY set: {model} seed={seed}")
    t0 = time.time()
    r = None
    for attempt in range(3):
        try:
            r = httpx.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300).json()
            break
        except httpx.HTTPError:
            if attempt == 2:
                raise
            time.sleep(5)
    msg = (r or {}).get("message", {})
    out = {"content": msg.get("content", "") or "",
           "tool_calls": msg.get("tool_calls") or []}
    secs = time.time() - t0
    _db.execute("INSERT OR REPLACE INTO c VALUES (?,?,?,?,datetime('now'))",
                (k, json.dumps(out), secs, model))
    _db.commit()
    out.update(secs=secs, cached=False)
    return out


def cache_stats() -> dict:
    rows = _db.execute("SELECT model, COUNT(*), AVG(secs) FROM c GROUP BY model").fetchall()
    return {m: {"calls": n, "mean_secs": round(s or 0, 2)} for m, n, s in rows}
