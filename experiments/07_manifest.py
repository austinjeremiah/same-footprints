"""Phase 7.5 — the run manifest: the only source of model names in the report."""
import collections
import glob
import json
import subprocess

from footprints.llm import cache_stats

eps = [json.load(open(f)) for f in sorted(glob.glob("results/episodes/*.json"))]
try:
    design = [json.loads(line) for line in open("results/summary/design.jsonl")
              if line.strip()]
except FileNotFoundError:
    design = []

by = collections.Counter((e["model"], e["harness"], e["level"]) for e in eps)
manifest = {
    "models_run": sorted({e["model"] for e in eps}),
    "model_families": sorted({e["model"].split(":")[0].rstrip("0123456789.")
                              for e in eps}),
    "episodes_planned": len(design),
    "episodes_completed": len(eps),
    "episodes_errored": sum(bool(e["error"]) for e in eps),
    "operators": len({e["operator_id"] for e in eps}),
    "harnesses": sorted({e["harness"] for e in eps}),
    "levels": sorted({e["level"] for e in eps}),
    "cells": {f"{m}|{h}|{lv}": n for (m, h, lv), n in sorted(by.items())},
    "total_wall_secs": round(sum(e["wall_secs"] for e in eps), 1),
    "cache": cache_stats(),
    "ollama_version": subprocess.run(["ollama", "--version"], capture_output=True,
                                     text=True).stdout.strip(),
    "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                 text=True).stdout.strip(),
}
json.dump(manifest, open("results/run_manifest.json", "w"), indent=1)
print(json.dumps({k: manifest[k] for k in
                  ("models_run", "episodes_planned", "episodes_completed",
                   "episodes_errored", "operators", "ollama_version")}, indent=1))
