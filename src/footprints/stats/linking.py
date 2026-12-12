"""The calibrated linking test (R3).

Link two traces only when their match is rarer than independent operators of the
same model produce by chance:

1. Score each pair by a log likelihood ratio summed over footprints, fit on
   training pairs only.
2. Build a model-conditional null from independent pairs of the same model in the
   calibration split. Independent agents of one model collide far more than
   agents of different models, so one global threshold would be wrong.
3. p-value = share of null pairs scoring at least as high. Link if p <= alpha.
4. For many candidate pairs at once, control the false discovery rate with
   Benjamini-Hochberg.

The likelihood ratio is reported as evidence strength only. It is deliberately
not turned into a posterior probability, because that needs a base rate of
same-operator pairs which is unknown in the wild.
"""
import numpy as np
import pandas as pd

from ..features.pairs import FEATURES

BINS = {f: [-0.01, 0.2, 0.4, 0.6, 0.8, 1.01] for f in FEATURES}


class LRScorer:
    """Per-feature binned likelihood ratios, Laplace smoothed."""

    def fit(self, pairs: pd.DataFrame):
        self.tables = {}
        same = pairs[pairs.same_operator]
        ind = pairs[~pairs.same_operator & ~pairs.same_template]
        for f in FEATURES:
            b = BINS[f]
            hs = np.histogram(same[f].dropna(), b)[0] + 1.0      # Laplace smoothing
            hi = np.histogram(ind[f].dropna(), b)[0] + 1.0
            self.tables[f] = np.log((hs / hs.sum()) / (hi / hi.sum()))
        return self

    def score(self, pairs: pd.DataFrame) -> np.ndarray:
        s = np.zeros(len(pairs))
        for f in FEATURES:
            v = pairs[f].values.astype(float)
            idx = np.clip(np.digitize(np.nan_to_num(v, nan=-1), BINS[f]) - 1,
                          0, len(BINS[f]) - 2)
            # a missing footprint is no evidence either way, not evidence against
            s += np.where(np.isnan(v), 0.0, self.tables[f][idx])
        return s


class ConditionalNull:
    """Score distribution of independent same-model pairs, per model family."""

    def fit(self, cal_pairs: pd.DataFrame, scorer: LRScorer):
        ind = cal_pairs[~cal_pairs.same_operator & ~cal_pairs.same_template
                        & cal_pairs.same_model]
        sc = scorer.score(ind)
        fams = ind.fam_a.values
        self.null = {m: np.sort(sc[fams == m]) for m in np.unique(fams)
                     if (fams == m).sum() > 0}
        if not self.null:
            raise ValueError("No independent same-model calibration pairs")
        # the most collision-prone family, used when the model is unknown
        self.worst = max(self.null, key=lambda m: np.median(self.null[m]))
        return self

    def pvalue(self, score: float, family=None) -> float:
        null = self.null.get(family, self.null[self.worst])
        above = len(null) - np.searchsorted(null, score, side="left")
        return (1 + above) / (1 + len(null))


def bh(pvals, q=0.05):
    """Benjamini-Hochberg: returns a boolean mask of discoveries."""
    p = np.asarray(pvals)
    if not len(p):
        return np.zeros(0, bool)
    order = np.argsort(p)
    m = len(p)
    thresh = q * (np.arange(1, m + 1) / m)
    passed = p[order] <= thresh
    k = np.max(np.nonzero(passed)[0]) + 1 if passed.any() else 0
    out = np.zeros(m, bool)
    out[order[:k]] = True
    return out
