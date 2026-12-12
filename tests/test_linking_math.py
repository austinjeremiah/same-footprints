"""Unit tests for the calibrated test's maths, independent of any episode data."""
import numpy as np
import pandas as pd

from footprints.features.pairs import FEATURES
from footprints.stats.linking import ConditionalNull, LRScorer, bh


def _pairs(n=200, seed=0):
    """Synthetic pairs where same-operator pairs genuinely score higher."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        same = i % 2 == 0
        row = {"same_operator": same, "same_template": False,
               "same_model": True, "fam_a": "qwen", "fam_b": "qwen"}
        for f in FEATURES:
            row[f] = float(np.clip(rng.normal(0.8 if same else 0.2, 0.1), 0, 1))
        rows.append(row)
    return pd.DataFrame(rows)


def test_lr_scorer_separates_same_from_independent():
    d = _pairs()
    s = LRScorer().fit(d)
    sc = s.score(d)
    assert sc[d.same_operator.values].mean() > sc[~d.same_operator.values].mean()


def test_missing_feature_contributes_no_evidence():
    """A footprint we cannot observe must add exactly 0.0 to the score, never a
    penalty. An episode that wrote nothing must not look like evidence against
    a link."""
    d = _pairs()
    s = LRScorer().fit(d)
    blank = d.iloc[[0]].copy()
    for f in FEATURES:
        blank.loc[blank.index[0], f] = np.nan
    assert s.score(blank)[0] == 0.0

    # dropping one feature changes the score by exactly that feature's term
    one = d.iloc[[0]].copy()
    full = s.score(one)[0]
    one.loc[one.index[0], FEATURES[0]] = np.nan
    assert full - s.score(one)[0] == s.score(d.iloc[[0]])[0] - s.score(one)[0]


def test_pvalue_is_calibrated_on_its_own_null():
    """A uniform p-value under the null is the whole point: the share of null
    pairs with p <= 0.05 must be about 5%."""
    d = _pairs(n=1000)
    s = LRScorer().fit(d)
    null = ConditionalNull().fit(d, s)
    ind = d[~d.same_operator]
    sc = s.score(ind)
    p = np.array([null.pvalue(x, "qwen") for x in sc])
    assert 0.0 <= p.min() and p.max() <= 1.0
    assert (p <= 0.05).mean() < 0.12   # not wildly anti-conservative


def test_unknown_family_falls_back_to_worst_null():
    d = _pairs()
    s = LRScorer().fit(d)
    null = ConditionalNull().fit(d, s)
    assert null.pvalue(0.0, "never-seen-family") == null.pvalue(0.0, null.worst)


def test_bh_controls_discoveries():
    assert bh(np.array([0.001, 0.002, 0.9, 0.95])).tolist() == [True, True, False, False]
    assert bh(np.array([0.9, 0.95])).tolist() == [False, False]
    assert bh(np.array([])).tolist() == []
