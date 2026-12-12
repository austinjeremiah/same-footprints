"""Shared splits, so Phases 10, 11, 12 and 13 all use exactly the same ones.

Splits are defined over operators, never over pairs, so no operator appears on
both sides of a split. The held-out family is read from docs/plan.md, which was
committed before any data existed.
"""
import json
import re

import numpy as np
import pandas as pd


def holdout_family(plan_path="docs/plan.md") -> str:
    text = open(plan_path).read()
    m = re.search(r"recorded here:\s*\*\*(\w+)\*\*", text)
    if not m:
        m = re.search(r"recorded here:\s*(\w+)", text)
    if not m:
        raise SystemExit("Could not read the held-out family from docs/plan.md")
    return m.group(1).strip()


def load_splits(summary="results/summary"):
    """Returns (train, cal, testA, testB, by, holdout)."""
    fps = json.load(open(f"{summary}/footprints.json"))
    by = {f["episode_id"]: f for f in fps}
    pairs = pd.read_parquet(f"{summary}/pairs.parquet")
    hold = holdout_family()

    ops = sorted({f["operator_id"] for f in fps
                  if f["family"] != hold and not f["excluded"]})
    rng = np.random.default_rng(20261212)
    ops = list(ops)
    rng.shuffle(ops)
    cut1, cut2 = int(0.5 * len(ops)), int(0.7 * len(ops))
    train_ops, cal_ops, testA_ops = set(ops[:cut1]), set(ops[cut1:cut2]), set(ops[cut2:])

    op_a = pairs.a.map(lambda e: by[e]["operator_id"])
    op_b = pairs.b.map(lambda e: by[e]["operator_id"])

    def within(s):
        return pairs[op_a.isin(s) & op_b.isin(s)]

    train, cal, testA = within(train_ops), within(cal_ops), within(testA_ops)
    testB = pairs[(pairs.fam_a == hold) & (pairs.fam_b == hold)]
    return train, cal, testA, testB, by, hold


def split_sizes():
    train, cal, testA, testB, by, hold = load_splits()
    return {"holdout_family": hold,
            "train_pairs": len(train), "cal_pairs": len(cal),
            "testA_pairs": len(testA), "testB_pairs": len(testB),
            "train_same_op": int(train.same_operator.sum()),
            "testA_same_op": int(testA.same_operator.sum()),
            "testB_same_op": int(testB.same_operator.sum())}
