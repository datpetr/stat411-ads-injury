"""Optional test: how well do imputation methods recover hidden values of the numeric predictors?

Known values are hidden in a copy of the data; the saved data is not changed. No numeric
variable is actually missing; this prepares for the case that the instructor asks for 5-10%
missing values.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imputation import NUMERIC, NumericImputer
from matplotlib.patches import Patch
from scipy.stats import ks_2samp

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_imputed_current.csv",
                keep_default_na=False, na_values=[""])
assert d[NUMERIC].notna().all().all(), "numeric variables should have no missing values"
METHODS = ["mean", "regression", "knn", "pmm"]

rows = []
for c in NUMERIC:
    for rep in range(30):
        rng = np.random.default_rng(SEED + rep)
        hide = rng.choice(d.index.to_numpy(), size=len(d) // 10, replace=False)
        test = d.copy()
        truth = test.loc[hide, c].to_numpy(dtype=float)
        test.loc[hide, c] = np.nan
        for method in METHODS:
            guess = NumericImputer([c], method, seed=SEED + rep).fit(test).transform(test).loc[hide, c]
            guess = guess.to_numpy(dtype=float)
            rows.append({"variable": c, "method": method, "repeat": rep,
                         "rmse": float(np.sqrt(np.mean((guess - truth) ** 2))),
                         "mae": float(np.mean(np.abs(guess - truth))),
                         "ks": float(ks_2samp(guess, truth, method="asymp").statistic),
                         "whole_numbers": float(np.mean(guess == np.round(guess))),
                         "zero_share": float(np.mean(guess == 0)),
                         "true_zero_share": float(np.mean(truth == 0))})
res = pd.DataFrame(rows)
res.to_csv(TABLES / "06_numeric_imputation_repeats.csv", index=False)

summary = res.groupby(["variable", "method"]).agg(
    rmse=("rmse", "mean"), mae=("mae", "mean"), ks=("ks", "mean"),
    whole_numbers=("whole_numbers", "mean"), zero_share=("zero_share", "mean"),
    true_zero_share=("true_zero_share", "mean")).reset_index()
base = summary[summary["method"] == "mean"].set_index("variable")["rmse"]
summary["rmse_vs_mean"] = summary["rmse"] / summary["variable"].map(base)
summary.round(6).to_csv(TABLES / "06_numeric_imputation_summary.csv", index=False)
pd.set_option("display.width", 200)
print(summary.pivot(index="variable", columns="method", values="rmse_vs_mean").round(3).to_string())
print("\nKS distance (0 = same distribution):")
print(summary.pivot(index="variable", columns="method", values="ks").round(3).to_string())
print("\nshare of imputed values that are whole numbers:")
print(summary.pivot(index="variable", columns="method", values="whole_numbers").round(3).to_string())
sp = summary[summary["variable"] == "speed_mph"].set_index("method")
print("\nspeed: share of imputed values equal to 0 (true share", round(sp["true_zero_share"].iloc[0], 3), "):")
print(sp["zero_share"].round(3).to_string())

# Figure
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
labels = {"speed_mph": "Speed", "model_year": "Model\nyear", "hour": "Hour", "inc_month": "Month",
          "n_sv_contact": "ADS\ncontacts", "n_cp_contact": "Partner\ncontacts"}
colors = {"mean": "#BBBBBB", "regression": "#F2B85B", "knn": "#9AB3CF", "pmm": "#4C78A8"}
names = {"mean": "Mean", "regression": "Regression", "knn": "k-NN", "pmm": "PMM"}
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7))
for ax, (col, title, ylab) in zip(axes[:2], [("rmse_vs_mean", "(a) Error (lower is better)", "Error relative to the mean"),
                                           ("ks", "(b) Distribution distance (lower is better)", "KS distance")]):
    for j, m in enumerate(METHODS):
        s = summary[summary["method"] == m].set_index("variable").loc[NUMERIC, col]
        ax.bar(np.arange(len(NUMERIC)) + (j - 1.5) * 0.2, s, width=0.19, color=colors[m])
    ax.set_xticks(range(len(NUMERIC)), [labels[c].replace("\n", " ") for c in NUMERIC], fontsize=5.5,
                  rotation=40, ha="right")
    ax.set_title(title, fontsize=7.5)
    ax.set_ylabel(ylab)
axes[0].axhline(1, color="grey", ls=":", lw=1)
sp = summary[summary["variable"] == "speed_mph"].set_index("method")
axes[2].bar([0] + list(range(1, 5)), [100 * sp["true_zero_share"].iloc[0]] + [100 * sp.loc[m, "zero_share"] for m in METHODS],
            color=["black"] + [colors[m] for m in METHODS])
axes[2].set_xticks(range(5), ["True"] + [names[m] for m in METHODS], fontsize=6.5, rotation=40, ha="right")
axes[2].set_ylabel("Imputed speeds equal to 0 (%)")
axes[2].set_title("(c) The zero spike of speed", fontsize=7.5)
fig.legend(handles=[Patch(color=colors[m], label=names[m]) for m in METHODS], loc="lower center",
           ncol=4, fontsize=7, frameon=False)
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(FIG / "06_numeric_imputation.pdf")
fig.savefig(FIG / "06_numeric_imputation.png", dpi=200)
