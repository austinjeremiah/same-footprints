"""Phase 9 — the fingerprint paradox (R2 / H2)."""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

from footprints.stats.paradox import feature_weights, model_id, operator_link_auc

fps = json.load(open("results/summary/footprints.json"))
by = {f["episode_id"]: f for f in fps}
pairs = pd.read_parquet("results/summary/pairs.parquet")

n_families = len({f["family"] for f in fps if not f["excluded"]})
if n_families < 2:
    raise SystemExit(f"Model identification needs >=2 families, found {n_families}")

f1, y, pred = model_id(fps)
auc, scored = operator_link_auc(pairs, by)

rng = np.random.default_rng(0)
f1_ci = np.percentile([f1_score(y[i], pred[i], average="macro")
                       for i in (rng.integers(0, len(y), len(y)) for _ in range(500))],
                      [2.5, 97.5])
ys = scored.same_operator.values.astype(int)
ss = scored.score.values
auc_boot = [roc_auc_score(ys[i], ss[i])
            for i in (rng.integers(0, len(ys), len(ys)) for _ in range(500))
            if ys[i].min() != ys[i].max()]
auc_ci = np.percentile(auc_boot, [2.5, 97.5])

res = {"model_id_macro_f1": f1, "f1_ci": list(f1_ci),
       "operator_link_auc": auc, "auc_ci": list(auc_ci),
       "n_families": n_families,
       "H2_supported": bool(f1 >= 0.70 and auc <= 0.65),
       "confusion": pd.crosstab(y, pred).to_dict(),
       "link_feature_weights": feature_weights(pairs, by)}
json.dump(res, open("results/summary/p09_paradox.json", "w"), indent=1, default=float)
scored.to_parquet("results/summary/p09_link_scores.parquet")
print(json.dumps({k: res[k] for k in
                  ("model_id_macro_f1", "operator_link_auc", "H2_supported",
                   "link_feature_weights")}, indent=1, default=float))
