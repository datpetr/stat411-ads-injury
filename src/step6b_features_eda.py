"""Step 6b: new features and their EDA on the training set (imputed set 1); redundancy check.

Tables 6b_*.csv, figures reports/figures/step6_features/6b_*.png, data/processed/step6_features_{train,test}.csv
(all 5 imputed sets, long).
"""
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from feature_tools import design, gvif, references
from step6_tools import (BINARY, CANDIDATES, DATA, FIGS, NOMINAL, NUMERIC, TABLES, assoc, cramers_v, make_features,
                         strength_with_injury, wilson)

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11, "figure.titlesize": 12})
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#888888"

tr_all = make_features(pd.read_csv(DATA / "step6_train_imputed.csv"))
te_all = make_features(pd.read_csv(DATA / "step6_test_imputed.csv"))
keep = ["report_id", "y", "imp"] + CANDIDATES
tr_all[keep].to_csv(DATA / "step6_features_train.csv", index=False)
te_all[keep].to_csv(DATA / "step6_features_test.csv", index=False)
tr = tr_all[tr_all.imp == 1].reset_index(drop=True)
y = tr.y

# ---------- categorical and binary features: share per level, test, strength ----------
rows, tests = [], []
for f in NOMINAL + BINARY:
    t = pd.crosstab(tr[f], y)
    for lv, r in t.iterrows():
        lo, hi = wilson(r[1], r.sum())
        rows.append({"feature": f, "level": lv, "records": int(r.sum()), "injured": int(r[1]), "injury share %": 100 * r[1] / r.sum(),
                     "95% low": 100 * lo, "95% high": 100 * hi})
    chi2, p, dof, exp = stats.chi2_contingency(t, correction=False)
    two = t.shape == (2, 2)
    ok = exp.min() >= 5 if two else (exp.min() >= 1 and (exp < 5).mean() <= 0.2)
    p_use, test = (p, "chi-square") if ok else ((stats.fisher_exact(t.values)[1], "Fisher") if two else (p, "chi-square (Cochran rule fails)"))
    row = {"feature": f, "test": test, "p": p_use, "V / phi": np.sqrt(chi2 / len(tr) / min(t.shape[0] - 1, 1))}
    if two:
        a = t.values.astype(float) + (0.5 if (t.values == 0).any() else 0)
        lor, se = np.log(a[1, 1] * a[0, 0] / (a[1, 0] * a[0, 1])), np.sqrt((1 / a).sum())
        row.update({"OR": np.exp(lor), "OR low": np.exp(lor - 1.96 * se), "OR high": np.exp(lor + 1.96 * se)})
    tests.append(row)
levels = pd.DataFrame(rows)
cat = pd.DataFrame(tests)

# ---------- numeric features: Welch t ----------
nrows = []
for f in NUMERIC:
    a, b = tr.loc[y == 1, f], tr.loc[y == 0, f]
    r = stats.ttest_ind(a, b, equal_var=False)
    sp = np.sqrt(((len(a) - 1) * a.var() + (len(b) - 1) * b.var()) / (len(a) + len(b) - 2))
    sk = max(abs(stats.skew(a)), abs(stats.skew(b)))
    nrows.append({"feature": f, "mean injured": a.mean(), "mean not injured": b.mean(), "difference": a.mean() - b.mean(), "Welch t p": r.pvalue,
                  "Hedges g": (a.mean() - b.mean()) / sp * (1 - 3 / (4 * len(tr) - 9)), "worst skewness": sk,
                  "large-sample rule (n > 25 x skew^2) met": bool(min(len(a), len(b)) > 25 * sk ** 2),
                  "point-biserial r": stats.pointbiserialr(y, tr[f]).statistic})
num = pd.DataFrame(nrows)
allp = pd.concat([cat[["feature", "p"]], num[["feature", "Welch t p"]].rename(columns={"Welch t p": "p"})])
allp["Holm p"] = multipletests(allp.p, method="holm")[1]
cat = cat.merge(allp[["feature", "Holm p"]], on="feature")
num = num.merge(allp[["feature", "Holm p"]], on="feature")

# ---------- redundancy ----------
A = pd.DataFrame(index=CANDIDATES, columns=CANDIDATES, dtype=float)
for i, a in enumerate(CANDIDATES):
    for b in CANDIDATES[i:]:
        A.loc[a, b] = A.loc[b, a] = 1.0 if a == b else assoc(tr, a, b)
strength = {f: strength_with_injury(tr, f) for f in CANDIDATES}
pairs = [(a, b, A.loc[a, b]) for i, a in enumerate(CANDIDATES) for b in CANDIDATES[i + 1:] if A.loc[a, b] >= 0.7]
# the stronger link with injury is kept; two exceptions (see step_6_plan.md): company is a fixed adjustment variable, and night
# (one column, checked in step 5) is kept instead of the hour sine / cosine pair (two columns for one idea)
EXCEPT = {("company_group", "operator_present"): "both", ("night", "hour_cos"): "night"}


def pick(a, b):
    k = EXCEPT.get((a, b)) or EXCEPT.get((b, a))
    return k or (a if strength[a] >= strength[b] else b)


red = pd.DataFrame([{"feature 1": a, "feature 2": b, "association": v, "link with injury 1": strength[a], "link with injury 2": strength[b],
                     "keep": pick(a, b)} for a, b, v in pairs])
dropped = set()
for r in red.itertuples():
    if r.keep != "both":
        dropped.add(r._2 if r.keep == r._1 else r._1)
dropped.add("hour_sin")  # the sine goes with the cosine that night replaces
rest = [f for f in CANDIDATES if f not in dropped]
pd.DataFrame({"feature": rest}).to_csv(TABLES / "6b_candidates.csv", index=False)
gv = gvif(design(tr, rest, references(tr)))
gv_all = gvif(design(tr, CANDIDATES, references(tr)))

levels.round(3).to_csv(TABLES / "6b_levels.csv", index=False)
cat.round(5).to_csv(TABLES / "6b_categorical_tests.csv", index=False)
num.round(5).to_csv(TABLES / "6b_numeric_tests.csv", index=False)
A.round(3).to_csv(TABLES / "6b_association_matrix.csv")
red.round(3).to_csv(TABLES / "6b_redundant_pairs.csv", index=False)
gv_all.round(3).assign(set="all candidates").to_csv(TABLES / "6b_gvif_all.csv", index=False)
gv.round(3).assign(set="after removing near-copies").to_csv(TABLES / "6b_gvif_after.csv", index=False)

# ---------- figures ----------
fig, axes = plt.subplots(2, 2, figsize=(10, 6.2), gridspec_kw={"width_ratios": [1, 2.2]})
for r, f in enumerate(["log_speed", "vehicle_age"]):
    data = [tr.loc[y == 0, f], tr.loc[y == 1, f]]
    axes[r][0].boxplot(data, tick_labels=["not injured", "injured"], patch_artist=True, boxprops=dict(facecolor="#dddddd"), medianprops=dict(color="k"))
    axes[r][0].set_ylabel(f.replace("_", " "))
    bins = np.arange(-0.5, tr[f].max() + 1.5, 1) if f == "vehicle_age" else 30
    axes[r][1].hist(data[0], bins=bins, density=True, alpha=0.6, color=GREY, label="not injured")
    axes[r][1].hist(data[1], bins=bins, density=True, alpha=0.6, color=ORANGE, label="injured")
    axes[r][1].set_xlabel(f.replace("_", " ")); axes[r][1].set_ylabel("share of group"); axes[r][1].legend(frameon=False, fontsize=8.5)
fig.suptitle("New numeric features by injury (training set)")
fig.tight_layout(); fig.savefig(FIGS / "6b_numeric_features.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(A.values.astype(float), vmin=0, vmax=1, cmap="Greys")
ax.set_xticks(range(len(CANDIDATES))); ax.set_xticklabels(CANDIDATES, rotation=90); ax.set_yticks(range(len(CANDIDATES))); ax.set_yticklabels(CANDIDATES)
for i in range(len(CANDIDATES)):
    for j in range(len(CANDIDATES)):
        v = A.values[i, j]
        ax.text(j, i, f"{v:.1f}" if i != j else "", ha="center", va="center", fontsize=7, color="white" if v > 0.5 else "black")
ax.set_title("Association between candidate features\n(Cramer's V, eta or |Spearman|; 0.7 or more = near-copy)")
fig.colorbar(im, shrink=0.7); fig.tight_layout(); fig.savefig(FIGS / "6b_association.png", dpi=150); plt.close(fig)

pd.set_option("display.width", 220, "display.max_columns", 30)
print(cat.round(4).to_string(index=False)); print(num.round(4).to_string(index=False)); print(red.round(3).to_string(index=False))
print("removed as near-copies:", sorted(dropped)); print(gv_all.round(2).to_string(index=False)); print(gv.round(2).to_string(index=False))
