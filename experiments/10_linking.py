"""Phase 10 — the calibrated linking test (R3 / H3), plus the naive comparison."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, "experiments")
from experiments_shared import load_splits  # noqa: E402

from footprints.stats.collisions import naive_link  # noqa: E402
from footprints.stats.linking import ConditionalNull, LRScorer  # noqa: E402

train, cal, testA, testB, by, hold = load_splits()
print(f"held-out family: {hold}; train={len(train)} cal={len(cal)} "
      f"testA={len(testA)} testB={len(testB)} pairs")

scorer = LRScorer().fit(train)
null = ConditionalNull().fit(cal, scorer)

res = {"holdout_family": hold,
       "lr_tables": {k: v.round(3).tolist() for k, v in scorer.tables.items()},
       "null_sizes": {k: int(len(v)) for k, v in null.null.items()},
       "worst_family": null.worst,
       "split_sizes": {"train": len(train), "cal": len(cal),
                       "testA": len(testA), "testB": len(testB)}}

main_rows = []
for name, d in (("A_unseen_operators", testA), ("B_unseen_family", testB)):
    for lvl in ("all", "E"):
        dd = d if lvl == "all" else d[d.a.map(lambda e: by[e]["level"]) == "E"]
        dd = dd[dd.same_model & ~dd.same_template]
        if not len(dd):
            res[f"{name}|{lvl}"] = {"note": "no pairs in this split"}
            continue
        s = scorer.score(dd)
        p = np.array([null.pvalue(x, fam) for x, fam in zip(s, dd.fam_a)])
        link = p <= 0.05
        ind = ~dd.same_operator.values
        same = dd.same_operator.values
        k, n = int(link[ind].sum()), int(ind.sum())
        nl = naive_link(dd).fillna(False).values
        entry = {
            "false_link_rate": k / max(1, n), "k": k, "n_independent": n,
            "H3_p_vs_0.10": binomtest(k, n, 0.10, alternative="less").pvalue if n else None,
            "H3_supported": bool(k / n <= 0.10) if n else None,
            "power_same_operator": float(link[same].mean()) if same.any() else None,
            "n_same": int(same.sum()),
            "naive_false_link_rate": float(nl[ind].mean()) if n else None,
            "naive_power": float(nl[same].mean()) if same.any() else None,
            "mean_log_lr_same": float(s[same].mean()) if same.any() else None,
            "mean_log_lr_ind": float(s[ind].mean()) if ind.any() else None,
        }
        res[f"{name}|{lvl}"] = entry
        main_rows.append({"test": name, "level": lvl,
                          "method": "calibrated", "false_links": entry["false_link_rate"],
                          "power": entry["power_same_operator"], "n_ind": n,
                          "n_same": entry["n_same"]})
        main_rows.append({"test": name, "level": lvl,
                          "method": "naive", "false_links": entry["naive_false_link_rate"],
                          "power": entry["naive_power"], "n_ind": n,
                          "n_same": entry["n_same"]})
        # keep scored test pairs for the dataset release and the dashboard
        if name == "A_unseen_operators" and lvl == "all":
            dd.assign(score=s, p_value=p, link=link).to_parquet(
                "results/summary/p10_link_scores_test.parquet")

pd.DataFrame(main_rows).to_csv("results/summary/p10_main_table.csv", index=False)
json.dump(res, open("results/summary/p10_linking.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in res.items()
                  if k not in ("lr_tables",)}, indent=1, default=float))
