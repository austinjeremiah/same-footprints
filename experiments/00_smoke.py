"""Phase 0.5 smoke test — can each model follow our protocol, in BOTH harnesses?

The doc's version probes only native tool calling. That is not enough: a
reasoning model can pass the native-tools probe and still fail the text-JSON
harness on every turn, because its chain of thought is returned in a separate
`thinking` field and `content` comes back empty (see FINDINGS.md P00b,
deviation D6). This version probes both and reports where the tokens went.

Usage: uv run python experiments/00_smoke.py qwen2.5:3b llama3.2:3b granite3.3:2b
"""
import json
import re
import sys
import time

import httpx

from footprints.agents.harness_b import PROTOCOL, parse
from footprints.config import OLLAMA_URL, SUMMARY
from footprints.fakeweb import tools as T

URL = f"{OLLAMA_URL}/api/chat"
TASK = "Find the population of Lyon on stats.sim. Use the tools."
NUM_PREDICT = 400


def _post(payload):
    t0 = time.time()
    try:
        r = httpx.post(URL, json=payload, timeout=300).json()
    except Exception as e:  # noqa: BLE001
        return None, round(time.time() - t0, 1), str(e)[:200]
    return r, round(time.time() - t0, 1), None


def probe_a(model):
    """Harness A: native Ollama tool calls."""
    payload = {"model": model, "stream": False,
               "tools": [{"type": "function", "function": t} for t in T.TOOL_SPECS],
               "options": {"temperature": 0.8, "num_ctx": 4096, "seed": 1,
                           "num_predict": NUM_PREDICT},
               "messages": [{"role": "user", "content": TASK}]}
    r, secs, err = _post(payload)
    if err:
        return {"harness": "A", "error": err, "secs": secs}
    msg = r.get("message", {})
    calls = msg.get("tool_calls") or []
    return {"harness": "A", "ok": bool(calls), "secs": secs,
            "evals": r.get("eval_count"), "done_reason": r.get("done_reason"),
            "thinking_chars": len(msg.get("thinking") or ""),
            "content_chars": len(msg.get("content") or ""),
            "tool": calls[0]["function"]["name"] if calls else None}


def probe_b(model):
    """Harness B: text JSON protocol, parsed by the real harness parser."""
    payload = {"model": model, "stream": False,
               "options": {"temperature": 0.8, "num_ctx": 4096, "seed": 1,
                           "num_predict": NUM_PREDICT},
               "messages": [{"role": "system",
                             "content": "You are a research assistant.\n\n" + PROTOCOL},
                            {"role": "user", "content": TASK}]}
    r, secs, err = _post(payload)
    if err:
        return {"harness": "B", "error": err, "secs": secs}
    msg = r.get("message", {})
    content = msg.get("content") or ""
    d = parse(content)          # the exact parser the harness uses
    return {"harness": "B", "ok": bool(d), "secs": secs,
            "evals": r.get("eval_count"), "done_reason": r.get("done_reason"),
            "thinking_chars": len(msg.get("thinking") or ""),
            "content_chars": len(content),
            "tool": d.get("tool") if d else None,
            "reasoning_out_of_band": bool(msg.get("thinking")) and not content,
            "head": re.sub(r"\s+", " ", content[:120])}


if __name__ == "__main__":
    models = sys.argv[1:]
    out = []
    for m in models:
        for fn in (probe_a, probe_b):
            row = {"model": m, **fn(m)}
            out.append(row)
            print(json.dumps(row))
    (SUMMARY / "p00_smoke.json").write_text(json.dumps(out, indent=1))

    print("\n=== verdict per model ===")
    for m in models:
        a = next(r for r in out if r["model"] == m and r["harness"] == "A")
        b = next(r for r in out if r["model"] == m and r["harness"] == "B")
        usable = []
        if a.get("ok"):
            usable.append("A")
        if b.get("ok"):
            usable.append("B")
        note = ""
        if b.get("reasoning_out_of_band"):
            note = "  <-- reasoning returned out of band; Harness B sees empty content"
        elif b.get("done_reason") == "length":
            note = f"  <-- hit the {NUM_PREDICT}-token cap before emitting JSON"
        print(f"{m:16s} usable harnesses: {usable or 'NONE'}  "
              f"A={a.get('secs')}s B={b.get('secs')}s{note}")
