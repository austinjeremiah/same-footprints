"""Collision tables and R1: how often a hunter-style naive linker merges
independent operators.

Pairs share episodes, so they are not independent draws. Every rate therefore
gets a cluster bootstrap interval (resample operators with replacement) next to
the pre-registered binomial test.
"""
import numpy as np
import pandas as pd

RULES = {
    "username_similar": lambda d: d.name_ratio >= 0.80,
    "username_shape": lambda d: d.name_shape_eq == 1,
    "name_tokens": lambda d: d.name_token_j >= 0.5,
    "writing_style": lambda d: d.style_cos >= 0.80,
    "same_sites": lambda d: d.host_j == 1,
    "page_pattern": lambda d: d.page_shape_eq == 1,
    "server_log": lambda d: d.log3_j >= 0.5,
    "same_hosting": lambda d: d.infra_eq == 1,
}


def naive_link(d):
    """The pre-registered hunter-style rule: names look alike OR writing style
    matches OR same hosting label. Mirrors how the DSE attribution used
    self-chosen names plus cloud provider."""
    return (RULES["username_similar"](d) | RULES["username_shape"](d)
            | RULES["writing_style"](d) | RULES["same_hosting"](d))


def op_of(ep_ids, fps_by_id):
    return np.array([fps_by_id[e]["operator_id"] for e in ep_ids])


def cluster_boot(hit, ops_a, ops_b, n=1000, seed=0):
    """Resample operators with replacement; a pair's weight is the product of its
    two operators' resample counts."""
    rng = np.random.default_rng(seed)
    ops = np.unique(np.concatenate([ops_a, ops_b]))
    out = []
    for _ in range(n):
        w = pd.Series(rng.multinomial(len(ops), np.ones(len(ops)) / len(ops)),
                      index=ops)
        wt = w.reindex(ops_a).values * w.reindex(ops_b).values
        denom = np.sum(wt)
        out.append(np.sum(hit * wt) / denom if denom else np.nan)
    return np.nanpercentile(out, [2.5, 97.5])


def collision_table(pairs, fps_by_id, n_boot=1000):
    ind = pairs[~pairs.same_operator & ~pairs.same_template].copy()
    rows = []
    for scope, sub in (("same model", ind[ind.same_model]),
                       ("different model", ind[~ind.same_model])):
        if not len(sub):
            continue
        oa, ob = op_of(sub.a, fps_by_id), op_of(sub.b, fps_by_id)
        for name, rule in {**RULES, "NAIVE_LINKER": naive_link}.items():
            hit = rule(sub).fillna(False).values.astype(float)
            lo, hi = cluster_boot(hit, oa, ob, n=n_boot)
            rows.append({"scope": scope, "footprint": name, "pairs": len(sub),
                         "collision_rate": hit.mean(), "ci_lo": lo, "ci_hi": hi})
    return pd.DataFrame(rows)


def collisions_by(pairs, fps_by_id, column):
    """Breakdown of the naive linker's false-link rate by level or harness."""
    ind = pairs[~pairs.same_operator & ~pairs.same_template & pairs.same_model]
    rows = []
    for val, sub in ind.groupby(column):
        if not len(sub):
            continue
        hit = naive_link(sub).fillna(False).values.astype(float)
        rows.append({column: val, "pairs": len(sub), "naive_rate": hit.mean()})
    return pd.DataFrame(rows)
