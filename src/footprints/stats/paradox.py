"""The fingerprint paradox (R2): the same footprints name the model easily while
separating operators of that model poorly.

Both tasks are grouped by operator (GroupKFold), so no classifier can memorise an
operator's persona across folds.
"""
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold

from ..features.pairs import FEATURES


def episode_matrix(fps):
    text = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                           max_features=20000)
    try:
        X_text = text.fit_transform([f["text"] or " " for f in fps])
    except ValueError:
        text = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1,
                               max_features=20000)
        X_text = text.fit_transform([f["text"] or " " for f in fps])
    dv = DictVectorizer()
    X_meta = dv.fit_transform([{
        **{f"shape={s}": 1 for s in f["name_shapes"]},
        **{f"tok={t}": 1 for t in f["name_tokens"]},
        **{f"host={h}": 1 for h in f["write_hosts"]},
        **{f"page={p}": 1 for p in f["page_shapes"]},
        **{f"log={a}|{b}|{c}": 1 for a, b, c in f["log"]},
        "n_steps": f["n_steps"],
    } for f in fps])
    return hstack([X_text, X_meta]).tocsr()


def model_id(fps, n_splits=5):
    """Task 1: name the model family from one episode's footprint. macro-F1."""
    fps = [f for f in fps if not f["excluded"]]
    X = episode_matrix(fps)
    y = np.array([f["family"] for f in fps])
    groups = np.array([f["operator_id"] for f in fps])
    n_splits = min(n_splits, len(np.unique(groups)))
    pred = np.empty_like(y)
    for tr, te in GroupKFold(n_splits).split(X, y, groups):
        clf = LogisticRegression(max_iter=2000, C=2.0).fit(X[tr], y[tr])
        pred[te] = clf.predict(X[te])
    return f1_score(y, pred, average="macro"), y, pred


def operator_link_auc(pairs, fps_by_id, n_splits=5):
    """Task 2: same operator or not, among pairs from the same model. ROC AUC."""
    d = pairs[pairs.same_model & ~pairs.same_template].copy()
    X = d[FEATURES].fillna(0).values
    y = d.same_operator.values.astype(int)
    groups = np.array([fps_by_id[a]["operator_id"] for a in d.a])
    n_splits = min(n_splits, len(np.unique(groups)))
    score = np.zeros(len(d))
    for tr, te in GroupKFold(n_splits).split(X, y, groups):
        clf = LogisticRegression(max_iter=2000,
                                 class_weight="balanced").fit(X[tr], y[tr])
        score[te] = clf.predict_proba(X[te])[:, 1]
    return roc_auc_score(y, score), d.assign(score=score)


def feature_weights(pairs, fps_by_id):
    """Which footprint carries the operator signal, for the paper's discussion."""
    d = pairs[pairs.same_model & ~pairs.same_template]
    X = d[FEATURES].fillna(0).values
    y = d.same_operator.values.astype(int)
    clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X, y)
    return dict(zip(FEATURES, clf.coef_[0].round(3).tolist()))
