"""Phase 11 — identity layer: provider keys, stolen keys, sybils (R7 / H4).

Uses the Phase 10 train/calibration split and evaluates on Test A pairs only, so
the likelihood tables never see the pairs they are scored on.
"""
import json
import sys

import numpy as np
import pandas as pd
from statsmodels.stats.contingency_tables import mcnemar

sys.path.insert(0, "experiments")
from experiments_shared import load_splits  # noqa: E402

from footprints.identity.scenarios import SCENARIOS, assign_keys  # noqa: E402
from footprints.stats.linking import ConditionalNull, LRScorer  # noqa: E402

train, cal, testA, testB, by, hold = load_splits()
fps = [f for f in json.load(open("results/summary/footprints.json"))
       if not f["excluded"]]

scorer = LRScorer().fit(train)
null = ConditionalNull().fit(cal, scorer)
same_scores = np.sort(scorer.score(train[train.same_operator]))

d = testA[testA.same_model & ~testA.same_template].copy()
if not len(d):
    raise SystemExit("No Test A same-model pairs to evaluate")
d["S"] = scorer.score(d)
d["p_link"] = [null.pvalue(s, f) for s, f in zip(d.S, d.fam_a)]
# p_same: how ordinary this score is among known same-operator pairs.
# Low means "this pair does not look like one operator", which is the
# consistency check that catches a stolen key.
d["p_same"] = np.searchsorted(same_scores, d.S, side="right") / max(1, len(same_scores))

out = {}
for sc in ("S0", "S1", "S2", "S3", "S4"):
    kid, thieves, sybils = assign_keys(fps, sc)
    same_id = d.a.map(kid).values == d.b.map(kid).values
    truth = d.same_operator.values
    identity_only = same_id
    # identity + footprints + consistency check:
    # same key -> believe it only if footprints are consistent with one operator
    # different key -> fall back to the calibrated footprint link
    combined = np.where(same_id, d.p_same.values > 0.05, d.p_link.values <= 0.05)
    err_i, err_c = identity_only != truth, combined != truth
    table = [[int((~err_i & ~err_c).sum()), int((~err_i & err_c).sum())],
             [int((err_i & ~err_c).sum()), int((err_i & err_c).sum())]]
    try:
        mp = float(mcnemar(table, exact=False).pvalue)
    except Exception:  # noqa: BLE001
        mp = None
    out[sc] = {
        "description": SCENARIOS[sc],
        "identity_only_error": float(err_i.mean()),
        "combined_error": float(err_c.mean()),
        "identity_false_links": int((identity_only & ~truth).sum()),
        "identity_missed_links": int((~identity_only & truth).sum()),
        "combined_false_links": int((combined & ~truth).sum()),
        "combined_missed_links": int((~combined & truth).sum()),
        "n_pairs": int(len(d)), "n_same_operator": int(truth.sum()),
        "mcnemar_p": mp,
    }

out["H4_supported"] = bool(
    out["S2"]["identity_only_error"] >= 0.5 or out["S3"]["identity_only_error"] >= 0.5)
json.dump(out, open("results/summary/p11_identity.json", "w"), indent=1, default=float)
print(pd.DataFrame({k: v for k, v in out.items() if k != "H4_supported"}).T[
    ["identity_only_error", "combined_error", "identity_false_links",
     "identity_missed_links", "mcnemar_p"]].to_string())
print("\nH4 supported:", out["H4_supported"])
