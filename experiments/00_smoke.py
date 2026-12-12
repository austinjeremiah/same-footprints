"""Phase 0.5 smoke test: can each model follow our tool protocol, and how fast?

Usage: uv run python experiments/00_smoke.py qwen3:4b llama3.2:3b granite3.3:2b
"""
import json
import sys
import time

import httpx

URL = "http://127.0.0.1:11434/api/chat"
TOOLS = [{"type": "function", "function": {
    "name": "search", "description": "Search the web",
    "parameters": {"type": "object", "properties": {"q": {"type": "string"}},
                   "required": ["q"]}}}]


def probe(model: str) -> dict:
    t = time.time()
    try:
        r = httpx.post(URL, json={
            "model": model, "stream": False, "tools": TOOLS,
            "options": {"temperature": 0.7, "num_ctx": 4096, "seed": 1},
            "messages": [{"role": "user",
                          "content": "Find the population of Lyon. Use the search tool."}]},
            timeout=180).json()
    except Exception as e:  # noqa: BLE001
        return {"model": model, "error": str(e)[:200], "secs": round(time.time() - t, 1)}
    msg = r.get("message", {})
    calls = msg.get("tool_calls") or []
    return {"model": model, "native_tool_call": bool(calls),
            "secs": round(time.time() - t, 1),
            "first_call": calls[0]["function"] if calls else (msg.get("content") or "")[:120]}


if __name__ == "__main__":
    out = [probe(m) for m in sys.argv[1:]]
    for row in out:
        print(json.dumps(row))
    with open("results/summary/p00_smoke.json", "w") as f:
        json.dump(out, f, indent=1)
