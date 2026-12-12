"""Phase 3.4 — one-episode sanity check.

Usage: uv run python experiments/03_one_episode.py qwen3:4b A
"""
import json
import sys

from footprints.agents import harness_a, harness_b
from footprints.fakeweb.world import World

model, harness = sys.argv[1], sys.argv[2]
w = World(seed=7, facts={"q1_population_lyon": ("522250", "t/lyon", True)})
H = harness_a if harness == "A" else harness_b
steps, ans = H.run(w, model, "You are a research assistant.",
                   "Find the population of Lyon from stats.sim. Use the tools.", seed=7)
print(json.dumps({"answer": ans, "n_steps": len(steps),
                  "tools": [s.get("tool") for s in steps],
                  "kinds": [s["kind"] for s in steps],
                  "cached_secs": round(sum(s["secs"] for s in steps), 1)}, indent=1))
