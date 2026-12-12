"""Harness A: native Ollama tool calls."""
import json

from ..fakeweb import tools as T
from ..llm import chat


def run(world, model, system, task, seed, max_steps=16):
    msgs = [{"role": "system", "content": system},
            {"role": "user", "content": task}]
    steps = []
    for i in range(max_steps):
        r = chat(model, msgs, tools=T.TOOL_SPECS, seed=seed * 100 + i)
        if not r["tool_calls"]:
            steps.append({"i": i, "kind": "text", "text": r["content"],
                          "secs": r["secs"]})
            msgs += [{"role": "assistant", "content": r["content"]},
                     {"role": "user",
                      "content": "Continue. Use a tool or call submit_answer."}]
            continue
        msgs.append({"role": "assistant", "content": r["content"],
                     "tool_calls": r["tool_calls"]})
        for tc in r["tool_calls"]:
            name = tc["function"]["name"]
            args = tc["function"].get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            if not isinstance(args, dict):
                args = {}
            obs = T.call(world, name, args)
            steps.append({"i": i, "kind": "tool", "tool": name, "args": args,
                          "obs": obs[:300], "text": r["content"], "secs": r["secs"]})
            msgs.append({"role": "tool", "content": obs})
            if name == "submit_answer":
                return steps, args.get("answer", "")
    return steps, None
