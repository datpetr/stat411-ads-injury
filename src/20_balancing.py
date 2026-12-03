"""Step F, part 3: base, Ridge, Lasso and Elastic Net, each imbalanced and balanced (SMOTE-NC, ROSE, cost-sensitive),
all in the nested CV of step E. Run with --summary to redo only the summary from the saved fold scores."""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from statsmodels.stats.multitest import multipletests

from model_tools import C_GRID, CAND, corrected_t, fit_tuned, metrics, model, outer_folds, prepare

warnings.filterwarnings("ignore", category=ConvergenceWarning)  # unpenalized fit on the separated all-features set
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT = TABLES / "20_nested_cv_folds.csv"

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = prepare(d[d["split"] == "train"].reset_index(drop=True))
x, y = tr, tr["y"].to_numpy()
CONFIGS = ([(inp, "none") for inp in ["selected", "all", "PCA"]] +
           [("all", pen) for pen in ["Ridge", "Lasso", "Elastic Net"]])
BALANCE = ["none", "SMOTE-NC", "ROSE", "cost-sensitive"]
name = lambda inp, pen: f"{pen} (all)" if pen != "none" else f"logistic ({inp})"

if "--summary" not in sys.argv:
    rows = []
    for fold, (a, b) in enumerate(outer_folds().split(x, y)):
        for inp, pen in CONFIGS:
            for bal in BALANCE:
                pipe, grid = model(inp, pen, bal, seed=411 + fold)
                best, params, thr = fit_tuned(pipe, grid, x.iloc[a], y[a], seed=411 + fold)
                p = best.predict_proba(x.iloc[b])[:, 1]
                extra = {k.split("__")[1]: v for k, v in params.items()}
                if inp == "PCA":
                    extra["pca_components"] = best.named_steps["pca"].k_
                rows.append({"fold": fold, "model": name(inp, pen), "balance": bal,
                             **metrics(y[b], p, thr), **extra})
        pd.DataFrame(rows).to_csv(OUT, index=False)  # saved after every fold
        print(f"fold {fold} done", flush=True)

folds = pd.read_csv(OUT)
folds["config"] = folds["model"] + " | " + folds["balance"]
MET = ["auc", "avg_precision", "brier", "calib_intercept", "calib_slope", "sensitivity", "specificity", "kappa", "f1",
       "balanced_accuracy", "accuracy", "threshold"]
summary = folds.groupby(["model", "balance"], sort=False)[MET].agg(["mean", "std"])
summary.columns = [f"{m}_{s}" for m, s in summary.columns]
summary = summary.reset_index()
summary.to_csv(TABLES / "20_summary.csv", index=False)
print(summary[["model", "balance", "auc_mean", "avg_precision_mean", "sensitivity_mean", "specificity_mean",
               "kappa_mean", "f1_mean", "calib_slope_mean", "brier_mean"]].round(3).to_string())

# Tuned values: how often the penalty sits at the edge of the grid
tuned = folds[folds["model"].str.contains("Ridge|Lasso|Elastic")].groupby(["model", "balance"])["C"].agg(
    at_low_edge=lambda s: (s == C_GRID.min()).mean(), at_high_edge=lambda s: (s == C_GRID.max()).mean(),
    median_C="median")
if "l1_ratio" in folds:
    tuned["l1_ratio_values"] = folds.groupby(["model", "balance"])["l1_ratio"].agg(
        lambda s: s.value_counts().to_dict() if s.notna().any() else "")
tuned.to_csv(TABLES / "20_tuning.csv")
print(tuned.to_string())

# Comparisons with the corrected t-test, Holm within each family
n_te = len(tr) // 5
n_tr = len(tr) - n_te


def compare(pairs, metric):
    out = []
    for (m1, b1), (m2, b2) in pairs:
        s1 = folds[(folds["model"] == m1) & (folds["balance"] == b1)].sort_values("fold")[metric].to_numpy()
        s2 = folds[(folds["model"] == m2) & (folds["balance"] == b2)].sort_values("fold")[metric].to_numpy()
        t, p = corrected_t(s1 - s2, n_tr, n_te)
        out.append({"metric": metric, "model": f"{m1} | {b1}", "against": f"{m2} | {b2}",
                    "difference": np.mean(s1 - s2), "t": t, "p": p})
    out = pd.DataFrame(out)
    out["p_holm"] = multipletests(out["p"], method="holm")[1]
    return out


models = folds["model"].unique()
balanced_vs = [((m, b), (m, "none")) for m in models for b in BALANCE[1:]]
penal_vs = [((m, "none"), ("logistic (all)", "none")) for m in models if m != "logistic (all)"]
comps = pd.concat([compare(balanced_vs, met) for met in ["auc", "sensitivity", "kappa", "f1", "calib_slope"]] +
                  [compare(penal_vs, met) for met in ["auc", "kappa", "brier", "calib_slope"]])
comps.to_csv(TABLES / "20_comparisons.csv", index=False)
print(comps[comps["p_holm"] < 0.05].round(4).to_string())

# Figure: AUC, and sensitivity against specificity, for every configuration
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
COL = {"none": "#4c72b0", "SMOTE-NC": "#dd8452", "ROSE": "#55a868", "cost-sensitive": "#c44e52"}
fig, ax = plt.subplots(1, 2, figsize=(8, 3.0), gridspec_kw={"width_ratios": [1.4, 1]})
order = list(dict.fromkeys(summary["model"]))
for j, bal in enumerate(BALANCE):
    s = summary[summary["balance"] == bal].set_index("model").loc[order]
    pos = np.arange(len(order)) + (j - 1.5) * 0.18
    ax[0].errorbar(s["auc_mean"], pos, xerr=s["auc_std"], fmt="o", ms=3, color=COL[bal], label=bal, lw=0.8)
    ax[1].scatter(s["specificity_mean"], s["sensitivity_mean"], s=14, color=COL[bal], label=bal)
ax[0].set_yticks(np.arange(len(order)), order)
ax[0].invert_yaxis()
ax[0].set_xlabel("AUC in the outer folds (mean and SD)")
ax[0].legend(frameon=False, fontsize=6, loc="lower left")
ax[1].set(xlabel="specificity", ylabel="sensitivity", xlim=(0.45, 0.8), ylim=(0.5, 0.85))
fig.tight_layout()
fig.savefig(ROOT / "reports/figures/20_comparison.pdf")
fig.savefig(ROOT / "reports/figures/20_comparison.png", dpi=200)
