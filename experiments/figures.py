"""F1 to F4, built only from the summary files. No number is typed here."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

FIG = "results/figures"
os.makedirs(FIG, exist_ok=True)
NAIVE_C, CAL_C = "#b2182b", "#2166ac"
plt.rcParams.update({"figure.dpi": 150, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})


def f1_collisions():
    tab = pd.read_csv("results/summary/p08_collisions.csv")
    order = [f for f in tab.footprint.unique() if f != "NAIVE_LINKER"] + ["NAIVE_LINKER"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    h = 0.38
    for off, (scope, c) in zip((h / 2, -h / 2),
                               (("same model", "#4a4a4a"), ("different model", "#bdbdbd"))):
        sub = tab[tab.scope == scope].set_index("footprint").reindex(order)
        y = np.arange(len(order)) + off
        err = np.vstack([(sub.collision_rate - sub.ci_lo).clip(lower=0),
                         (sub.ci_hi - sub.collision_rate).clip(lower=0)])
        colors = [NAIVE_C if f == "NAIVE_LINKER" else c for f in order]
        ax.barh(y, sub.collision_rate, height=h, color=colors,
                label=scope, edgecolor="white")
        ax.errorbar(sub.collision_rate, y, xerr=err, fmt="none",
                    ecolor="#222", elinewidth=0.8, capsize=2)
    ax.set_yticks(np.arange(len(order)))
    ax.set_yticklabels([o.replace("_", " ") for o in order])
    ax.set_xlabel("Collision rate among independent operator pairs")
    ax.set_title("Independent agents share footprints by default", loc="left")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(f"{FIG}/F1_collisions.png")
    plt.close(fig)


def f2_paradox():
    p9 = json.load(open("results/summary/p09_paradox.json"))
    scored = pd.read_parquet("results/summary/p09_link_scores.parquet")
    conf = pd.DataFrame(p9["confusion"]).fillna(0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.2, 3.6))
    im = a.imshow(conf.values, cmap="Blues")
    a.set_xticks(range(len(conf.columns)))
    a.set_xticklabels(conf.columns, rotation=45, ha="right")
    a.set_yticks(range(len(conf.index)))
    a.set_yticklabels(conf.index)
    for i in range(conf.shape[0]):
        for j in range(conf.shape[1]):
            v = conf.values[i, j]
            a.text(j, i, int(v), ha="center", va="center",
                   color="white" if v > conf.values.max() / 2 else "black", fontsize=8)
    a.set_xlabel("predicted family")
    a.set_ylabel("true family")
    a.set_title(f"Model ID: macro-F1 = {p9['model_id_macro_f1']:.2f}", loc="left")
    fig.colorbar(im, ax=a, fraction=0.046)

    from sklearn.metrics import roc_curve
    fpr, tpr, _ = roc_curve(scored.same_operator.astype(int), scored.score)
    b.plot(fpr, tpr, color=CAL_C, lw=1.8)
    b.plot([0, 1], [0, 1], "--", color="#999", lw=0.9)
    b.set_xlabel("false positive rate")
    b.set_ylabel("true positive rate")
    b.set_title(f"Operator linking: AUC = {p9['operator_link_auc']:.2f}", loc="left")
    fig.suptitle("Same footprints: the model is easy to name, the operator is not",
                 x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(f"{FIG}/F2_paradox.png")
    plt.close(fig)


def f3_nulls():
    p10 = json.load(open("results/summary/p10_linking.json"))
    try:
        test = pd.read_parquet("results/summary/p10_link_scores_test.parquet")
    except FileNotFoundError:
        test = None
    sizes = p10.get("null_sizes", {})
    fig, ax = plt.subplots(figsize=(7, 3.8))
    # the nulls themselves are not stored; show the test-score separation instead
    if test is not None and len(test):
        ind = test[~test.same_operator].score
        same = test[test.same_operator].score
        bins = np.histogram_bin_edges(test.score, bins=30)
        ax.hist(ind, bins=bins, color="#bdbdbd", label="independent pairs (null)")
        ax.hist(same, bins=bins, color=CAL_C, alpha=0.75,
                label="same-operator pairs")
        cut = np.percentile(ind, 95)
        ax.axvline(cut, color=NAIVE_C, ls="--", lw=1.2,
                   label="95th pct of independent")
        ax.set_xlabel("summed log likelihood ratio  S(a,b)")
        ax.set_ylabel("pairs")
    ax.set_title("Why one threshold for all models would fail\n"
                 f"null sizes per family: {sizes}", loc="left", fontsize=9)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{FIG}/F3_nulls.png")
    plt.close(fig)


def f4_identity():
    p11 = json.load(open("results/summary/p11_identity.json"))
    scs = [k for k in p11 if k.startswith("S")]
    idn = [p11[s]["identity_only_error"] for s in scs]
    com = [p11[s]["combined_error"] for s in scs]
    x = np.arange(len(scs))
    w = 0.38
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.bar(x - w / 2, idn, w, color=NAIVE_C, label="identity only")
    ax.bar(x + w / 2, com, w, color=CAL_C, label="identity + footprints + consistency")
    ax.set_xticks(x)
    ax.set_xticklabels(scs)
    ax.set_ylabel("attribution error rate")
    ax.set_title("Identity-only attribution fails where keys are shared, stolen or fresh",
                 loc="left", fontsize=9.5)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{FIG}/F4_identity.png")
    plt.close(fig)


if __name__ == "__main__":
    made = []
    for name, fn in (("F1", f1_collisions), ("F2", f2_paradox),
                     ("F3", f3_nulls), ("F4", f4_identity)):
        try:
            fn()
            made.append(name)
        except FileNotFoundError as e:
            print(f"skip {name}: {e}")
    print("figures made:", made)
