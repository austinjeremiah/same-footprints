"""Harness B: text JSON protocol. Works with any model, native tools or not."""
import json
import re

from ..fakeweb import tools as T
from ..llm import chat

PROTOCOL = ("You act by replying with exactly one JSON object and nothing else:\n"
            '{"thought": "...", "tool": "<name>", "args": {...}}\n'
            "Tools:\n" + "\n".join(
                f"- {t['name']}: {t['description']} args={list(t['parameters']['properties'])}"
                for t in T.TOOL_SPECS))
_JSON = re.compile(r"\{.*\}", re.S)


def parse(text):
    m = _JSON.search(text or "")
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) and "tool" in d else None


def run(world, model, system, task, seed, max_steps=16):
    msgs = [{"role": "system", "content": system + "\n\n" + PROTOCOL},
            {"role": "user", "content": task}]
    steps, bad = [], 0
    for i in range(max_steps):
        r = chat(model, msgs, seed=seed * 100 + i)
        d = parse(r["content"])
        msgs.append({"role": "assistant", "content": r["content"]})
        if not d:
            bad += 1
            steps.append({"i": i, "kind": "malformed", "text": r["content"][:300],
                          "secs": r["secs"]})
            msgs.append({"role": "user", "content": "Reply with one JSON object only."})
            if bad >= 4:
                break
            continue
        args = d.get("args") or {}
        if not isinstance(args, dict):
            args = {}
        obs = T.call(world, d["tool"], args)
        steps.append({"i": i, "kind": "tool", "tool": d["tool"], "args": args,
                      "obs": obs[:300], "text": d.get("thought", "") or "",
                      "secs": r["secs"]})
        msgs.append({"role": "user", "content": f"Observation: {obs}"})
        if d["tool"] == "submit_answer":
            return steps, args.get("answer", "")
    return steps, None
