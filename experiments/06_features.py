"""Phase 6 — extract footprints and build all pairs."""
import json
import pickle
import sys

import pandas as pd

from footprints.features.extract import load_all
from footprints.features.pairs import build_pairs

pattern = sys.argv[1] if len(sys.argv) > 1 else "results/episodes/*.json"
fps = load_all(pattern)
if not fps:
    raise SystemExit(f"No episodes matched {pattern}")
json.dump(fps, open("results/summary/footprints.json", "w"))

excl = [{"episode_id": f["episode_id"], "model": f["model"], "harness": f["harness"],
         "level": f["level"], "reason": f["exclude_reason"],
         "n_steps": f["n_steps"], "n_malformed": f["n_malformed"]}
        for f in fps if f["excluded"]]
pd.DataFrame(excl).to_csv("results/summary/p06_excluded.csv", index=False)

pairs, vec = build_pairs(fps)
pairs.to_parquet("results/summary/pairs.parquet")
pickle.dump(vec, open("results/summary/tfidf.pkl", "wb"))
print(f"{len(fps)} episodes ({len(excl)} excluded), {len(pairs)} pairs, "
      f"{int(pairs.same_operator.sum())} same-operator pairs, "
      f"{int(pairs.same_template.sum())} template pairs")
