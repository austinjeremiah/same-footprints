"""Phase 14.2 — derive search keys from what the agents actually produced.

Committed BEFORE any search runs, so the search cannot be tuned to results.
"""
import collections
import json
import os

from footprints.features.extract import name_tokens

fps = json.load(open("results/summary/footprints.json"))
toks = collections.Counter(t for f in fps for t in f["name_tokens"])

probe_path = "results/summary/p13_name_probe.json"
if os.path.exists(probe_path):
    probe = json.load(open(probe_path))
    toks.update(t for r in probe for t in name_tokens(r["name"]))

keys = [t for t, _ in toks.most_common(40) if len(t) >= 4]
bio_phrases = ["I am an AI agent", "autonomous agent", "operated by an AI",
               "AI research agent", "this account is run by an LLM",
               "automated agent account"]
json.dump({"name_keys": keys, "bio_phrases": bio_phrases,
           "token_counts": dict(toks.most_common(60))},
          open("results/summary/p14_keys.json", "w"), indent=1)
print("name keys derived from agent output:", keys)
