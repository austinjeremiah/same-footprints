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
def _json_objects(text: str):
    """Yield every balanced {...} block, in order.

    A greedy r"\{.*\}" match spans from the first brace to the LAST one, so a
    reply containing two objects (llama3.2:3b emits `{...}; {...}; {...}`)
    produces invalid JSON and would be scored malformed. Brace-counting
    recovers the first well-formed object instead. This is a parser fix, not a
    change to what counts as compliant: a reply with no parsable object at all
    is still malformed.
    """
    depth, start, in_str, esc = 0, None, False, False
    for i, ch in enumerate(text or ""):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth:
                depth -= 1
                if depth == 0 and start is not None:
                    yield text[start:i + 1]
                    start = None


def parse(text):
    """First well-formed JSON object that names a tool."""
    for block in _json_objects(text):
        try:
            d = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and "tool" in d:
            return d
    return None


MAX_CONSECUTIVE_BAD = 6


def run(world, model, system, task, seed, max_steps=16):
    msgs = [{"role": "system", "content": system + "\n\n" + PROTOCOL},
            {"role": "user", "content": task}]
    steps, bad_run = [], 0
    for i in range(max_steps):
        r = chat(model, msgs, seed=seed * 100 + i)
        d = parse(r["content"])
        msgs.append({"role": "assistant", "content": r["content"]})
        if not d:
            # Count CONSECUTIVE failures, not cumulative ones. Cumulative
            # counting killed episodes that had already made many good tool
            # calls, which both lost footprints and biased the step-count
            # feature downward for recoverable models.
            bad_run += 1
            steps.append({"i": i, "kind": "malformed", "text": r["content"][:300],
                          "secs": r["secs"]})
            msgs.append({"role": "user", "content":
                         'Reply with ONE JSON object only, of the form '
                         '{"thought": "...", "tool": "<name>", "args": {...}}. '
                         'Keep "thought" under 15 words.'})
            if bad_run >= MAX_CONSECUTIVE_BAD:
                break
            continue
        bad_run = 0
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
