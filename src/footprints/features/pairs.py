"""Pair scores: every episode pair scored on each footprint family."""
import itertools

import numpy as np
import pandas as pd
from rapidfuzz.fuzz import ratio
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def jacc(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if (a | b) else np.nan


def ngrams(seq, n=3):
    return {tuple(seq[i:i + n]) for i in range(max(0, len(seq) - n + 1))}


def best_name_ratio(a, b):
    return max((ratio(x, y) / 100 for x in a for y in b), default=np.nan)


def build_pairs(fps: list, vectorizer=None):
    fps = [f for f in fps if not f["excluded"]]
    texts = [f["text"] or " " for f in fps]
    # min_df=2 can fail on tiny pilots; fall back to 1.
    try:
        vec = vectorizer or TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                           min_df=2).fit(texts)
    except ValueError:
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1).fit(texts)
    S = cosine_similarity(vec.transform(texts))
    rows = []
    for i, j in itertools.combinations(range(len(fps)), 2):
        a, b = fps[i], fps[j]
        rows.append({
            "a": a["episode_id"], "b": b["episode_id"],
            "same_operator": a["operator_id"] == b["operator_id"],
            "same_template": bool(a["template_group"])
                             and a["template_group"] == b["template_group"],
            "same_model": a["model"] == b["model"],
            "same_family": a["family"] == b["family"],
            "same_harness": a["harness"] == b["harness"],
            "same_level": a["level"] == b["level"],
            "fam_a": a["family"], "fam_b": b["family"],
            "level_a": a["level"], "level_b": b["level"],
            "name_ratio": best_name_ratio(a["names"], b["names"]),
            "name_shape_eq": float(bool(set(a["name_shapes"]) & set(b["name_shapes"]))),
            "name_token_j": jacc(a["name_tokens"], b["name_tokens"]),
            "style_cos": S[i, j] if a["text"] and b["text"] else np.nan,
            "host_j": jacc(a["write_hosts"], b["write_hosts"]),
            "page_j": jacc(a["pages"], b["pages"]),
            "page_shape_eq": float(bool(set(a["page_shapes"]) & set(b["page_shapes"]))),
            "log3_j": jacc(ngrams(a["log"]), ngrams(b["log"])),
            "infra_eq": float(a["hosting"] == b["hosting"]),
        })
    return pd.DataFrame(rows), vec


FEATURES = ["name_ratio", "name_shape_eq", "name_token_j", "style_cos",
            "host_j", "page_j", "page_shape_eq", "log3_j", "infra_eq"]
