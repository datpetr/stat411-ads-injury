"""Step 7, interactions in the model: does a product term between two Full-set features improve the logistic model?
Part 1: Firth penalised likelihood-ratio test for each of the 21 pairs on the training set (5 imputed sets, Holm over pairs).
Part 2: nested cross-validated AUC of ridge with and without interaction terms (same 15 outer folds as step 7c)."""
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from feature_tools import design, groups_of, references
from step7_tools import FULL, SEED, TABLES, corrected_t, firth, holm, load, make_design, outer_folds

warnings.filterwarnings("ignore")
sets5 = load("train")
y = sets5[1].y.to_numpy()
folds = outer_folds(y)


def products(x, pairs):
    """Product columns of every dummy/number of feature a with every one of feature b (columns with no variation dropped later)."""
    feat = np.array(groups_of(x.columns))
    out = {}
    for a, b in pairs:
        for ca in x.columns[feat == a]:
            for cb in x.columns[feat == b]:
                out[f"{ca} x {cb}"] = x[ca] * x[cb]
    return pd.DataFrame(out, index=x.index)


PAIRS = list(combinations(FULL, 2))

# Part 1: likelihood-ratio tests on the training set
rows = []
for m, d in sets5.items():
    x = design(d, FULL, references(d)).astype(float)
    ll0 = firth(x, y)[2]
    for a, b in PAIRS:
        p = products(x, [(a, b)])
        p = p.loc[:, p.sum() >= 5]  # a product column needs at least 5 records to be estimable
        lr = 2 * (firth(pd.concat([x, p], axis=1), y)[2] - ll0) if p.shape[1] else np.nan
        rows.append({"imp": m, "pair": f"{a} x {b}", "df": p.shape[1], "lr": lr,
                     "p": stats.chi2.sf(lr, p.shape[1]) if p.shape[1] else np.nan})
t = pd.DataFrame(rows).dropna()
res = t.groupby("pair").agg(df=("df", "first"), lr=("lr", "mean"), p_median=("p", "median"), p_max=("p", "max")).reset_index()
res["p_holm"] = holm(res["p_median"].to_numpy())
res = res.sort_values("p_median").reset_index(drop=True)
res.to_csv(TABLES / "7f_interaction_tests.csv", index=False)
print(res.round(4).to_string())
print("pairs with raw median p < 0.05:", (res.p_median < 0.05).sum(), "| with Holm p < 0.05:", (res.p_holm < 0.05).sum())

# Part 2: cross-validated AUC, ridge tuned in inner folds (log-loss), z-scored columns
top = [tuple(s.split(" x ")) for s in res.loc[res.p_median < 0.05, "pair"]]
SPECS = {"main effects": [], "main + significant pairs": top, "main + all 21 pairs": PAIRS}
auc = {k: np.zeros((len(sets5), len(folds))) for k in SPECS}
for mi, (m, d) in enumerate(sets5.items()):
    for fi, (a, b) in enumerate(folds):
        xa, xb = make_design(d.iloc[a], d.iloc[b], FULL)
        for name, pairs in SPECS.items():
            if pairs:
                pa, pb = products(xa, pairs), products(xb, pairs)
                keep = pa.columns[pa.sum() >= 5]
                xa2, xb2 = pd.concat([xa, pa[keep]], axis=1), pd.concat([xb, pb[keep]], axis=1)
            else:
                xa2, xb2 = xa, xb
            sc = StandardScaler().fit(xa2)
            cv = LogisticRegressionCV(Cs=np.logspace(-3, 1.5, 25), cv=5, penalty="l2", scoring="neg_log_loss",
                                      max_iter=5000, random_state=SEED).fit(sc.transform(xa2), y[a])
            auc[name][mi, fi] = roc_auc_score(y[b], cv.predict_proba(sc.transform(xb2))[:, 1])
    print("imputed set", m, "done", flush=True)

out = []
base = auc["main effects"].mean(0)
n_tr, n_te = len(folds[0][0]), len(folds[0][1])
for name in SPECS:
    f = auc[name].mean(0)
    row = {"model": name, "n_pairs": len(SPECS[name]), "cv_auc": f.mean(), "sd_folds": f.std(ddof=1)}
    if name != "main effects":
        tt, p = corrected_t(f - base, n_tr, n_te)
        row.update({"diff_vs_main": (f - base).mean(), "t": tt, "p": p})
    out.append(row)
out = pd.DataFrame(out)
out.to_csv(TABLES / "7f_interaction_cv.csv", index=False)
print(out.round(4).to_string())
