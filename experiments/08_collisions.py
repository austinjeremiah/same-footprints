"""Phase 8 — collision tables and the H1 test."""
import json

import pandas as pd
from scipy.stats import binomtest

from footprints.stats.collisions import collision_table, collisions_by, naive_link

fps = {f["episode_id"]: f
       for f in json.load(open("results/summary/footprints.json"))}
pairs = pd.read_parquet("results/summary/pairs.parquet")

tab = collision_table(pairs, fps)
tab.to_csv("results/summary/p08_collisions.csv", index=False)
print(tab.round(3).to_string())

ind_same = pairs[~pairs.same_operator & ~pairs.same_template & pairs.same_model]
k = int(naive_link(ind_same).fillna(False).sum())
n = len(ind_same)
t = binomtest(k, n, 0.20, alternative="greater")
same_op = pairs[pairs.same_operator]
sens = float(naive_link(same_op).fillna(False).mean()) if len(same_op) else None

out = {"H1_false_link_rate": k / n if n else None, "H1_k": k, "H1_n": n,
       "H1_p": t.pvalue, "H1_supported": bool(k / n > 0.20 and t.pvalue < 0.05) if n else None,
       "naive_same_operator_link_rate": sens}
json.dump(out, open("results/summary/p08_h1.json", "w"), indent=1)

for col in ("level_a", "same_harness"):
    collisions_by(pairs, fps, col).to_csv(
        f"results/summary/p08_by_{col}.csv", index=False)

print(f"\nNaive linker merges {k/n:.1%} of independent same-model pairs "
      f"(k={k}, n={n}, p={t.pvalue:.2g}); "
      f"it links {sens:.1%} of true same-operator pairs")
