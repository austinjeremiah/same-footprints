"""Phase 12 — the shared-prompt blind spot (R8 / H5).

Pre-registered prediction: distinct operators that copy one prompt template are
linked at more than 3x the independent false-link rate.
"""
import json
import sys

from scipy.stats import fisher_exact

sys.path.insert(0, "experiments")
from experiments_shared import load_splits  # noqa: E402

from footprints.stats.linking import ConditionalNull, LRScorer  # noqa: E402

train, cal, testA, testB, by, hold = load_splits()
scorer = LRScorer().fit(train)
null = ConditionalNull().fit(cal, scorer)

d = testA[testA.same_model].copy()
if not len(d):
    raise SystemExit("No Test A same-model pairs")
d["p"] = [null.pvalue(s, f) for s, f in zip(scorer.score(d), d.fam_a)]
d["link"] = d.p <= 0.05

groups = {"template": d[d.same_template & ~d.same_operator],
          "independent": d[~d.same_template & ~d.same_operator],
          "same_operator": d[d.same_operator]}
rates = {k: {"link_rate": float(v.link.mean()) if len(v) else None, "n": len(v)}
         for k, v in groups.items()}

t, i = groups["template"], groups["independent"]
if len(t) and len(i):
    table = [[int(t.link.sum()), int((~t.link).sum())],
             [int(i.link.sum()), int((~i.link).sum())]]
    ratio = rates["template"]["link_rate"] / max(1e-9, rates["independent"]["link_rate"])
    odds, p = fisher_exact(table, alternative="greater")
    out = {**rates, "contingency": table, "ratio": ratio, "odds_ratio": float(odds),
           "fisher_p": float(p), "H5_supported": bool(ratio > 3 and p < 0.05)}
else:
    out = {**rates, "note": "not enough template or independent pairs in Test A",
           "ratio": None, "fisher_p": None, "H5_supported": None}

json.dump(out, open("results/summary/p12_blind_spot.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
