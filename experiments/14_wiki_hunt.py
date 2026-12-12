"""Phase 14 Stream B — read-only public wiki recent-changes scan.

No authentication, no writes, 1.1s between requests, generic User-Agent.
Coverage is part of the result even when nothing is found, so every site
scanned and every change read is counted.
"""
import json
import sys

import pandas as pd

from footprints.realworld.wiki_hunt import scan

endpoints = json.load(open("results/realworld/wiki_endpoints.json"))
done = set()
try:
    done = {json.loads(line)["site"]
            for line in open("results/realworld/wiki_coverage_partial.jsonl")}
except FileNotFoundError:
    pass

days = int(sys.argv[1]) if len(sys.argv) > 1 else 60
coverage = []
for ep in endpoints:
    if ep["site"] in done:
        print(f"skip {ep['site']} (already scanned)", flush=True)
        continue
    print(f"scanning {ep['site']} ...", flush=True)
    try:
        cov, rows = scan(ep["site"], ep["api"], days=days)
    except Exception as e:  # noqa: BLE001
        print(f"  FAILED {ep['site']}: {type(e).__name__}: {e}", flush=True)
        continue
    coverage.append(cov)
    with open("results/realworld/wiki_coverage_partial.jsonl", "a") as f:
        f.write(json.dumps(cov) + "\n")
    print(f"  {cov['changes_read']} changes read, {cov['hits']} hits", flush=True)

allcov = [json.loads(line)
          for line in open("results/realworld/wiki_coverage_partial.jsonl")]
pd.DataFrame(allcov).to_csv("results/realworld/wiki_coverage.csv", index=False)
print("\n=== COVERAGE ===", flush=True)
print(pd.DataFrame(allcov).to_string(), flush=True)
print(f"total changes read: {sum(c['changes_read'] for c in allcov)}", flush=True)
print(f"total flagged hits: {sum(c['hits'] for c in allcov)}", flush=True)
