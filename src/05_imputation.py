"""Step B, part 3: choose an imputation method, fill the missing predictors, check the result."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from eda_tools import chi_square_report
from matplotlib.patches import Patch
from imputation import CATEGORICAL, CategoricalImputer

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
TARGETS = [c for c in CATEGORICAL if d[c].isna().any()]
print("variables with missing values:", {c: int(d[c].isna().sum()) for c in TARGETS})

# 1. Which method recovers known values best? Hide 10% of the known values, 30 times.
# This only tests the methods; no value is removed from the saved data.
rows = []
for c in ["roadway_type", "sv_movement"]:
    known = d.index[d[c].notna()].to_numpy()
    for rep in range(30):
        rng = np.random.default_rng(SEED + rep)
        hide = rng.choice(known, size=len(known) // 10, replace=False)
        test = d.copy()
        truth = test.loc[hide, c].copy()
        test.loc[hide, c] = np.nan
        for method in ["mode", "knn", "logistic"]:
            fitted = CategoricalImputer([c], method).fit(test)
            guess = fitted.transform(test).loc[hide, c]
            rows.append({"variable": c, "method": method, "repeat": rep,
                         "accuracy": float((guess == truth).mean())})
acc = pd.DataFrame(rows)
summary = acc.groupby(["variable", "method"])["accuracy"].agg(["mean", "std"]).round(4)
summary.to_csv(TABLES / "05_imputation_accuracy.csv")
print("\nShare of hidden values recovered correctly (30 repeats):\n", summary.to_string())

# 2. Fill the 17 missing values with the method that recovered hidden values best
METHOD = summary["mean"].groupby("method").mean().idxmax()
print("\nmethod chosen:", METHOD)
imputer = CategoricalImputer(TARGETS, METHOD).fit(d)
filled = imputer.transform(d)
for c in TARGETS:
    filled[f"{c}_imputed"] = d[c].isna()
filled.to_csv(ROOT / "data/processed/sgo_ads_imputed_current.csv", index=False)
log = pd.concat([filled.loc[d[c].isna(), ["report_id", "reporting_entity", c]]
                 .rename(columns={c: "value"}).assign(variable=c) for c in TARGETS])
log.to_csv(TABLES / "05_imputed_values.csv", index=False)
print("\nvalues filled in:\n", log.groupby(["variable", "value"]).size().to_string())

# 3. Did the distribution change? Share of each level before (observed) and after.
dist = []
for c in TARGETS:
    before = d[c].value_counts(normalize=True)
    after = filled[c].value_counts(normalize=True)
    for level in after.index:
        dist.append({"variable": c, "level": level, "share_before": before.get(level, 0),
                     "share_after": after[level]})
dist = pd.DataFrame(dist)
dist["difference"] = dist["share_after"] - dist["share_before"]
dist.round(5).to_csv(TABLES / "05_distribution_before_after.csv", index=False)
print("\nlargest change in a level's share, by variable (percentage points):")
print((100 * dist.groupby("variable")["difference"].apply(lambda s: s.abs().max())).round(3).to_string())

# 4. Does filling in change the link with injury? (known injury only)
k0 = d.dropna(subset=["injury"])
y = (k0["injury"] == "yes").astype(int)
sens = []
for c in ["roadway_type", "sv_movement"]:
    cc = k0[c].dropna()
    a = chi_square_report(cc, y.loc[cc.index], SEED)
    imp = filled.loc[k0.index, c]
    b = chi_square_report(imp, y, SEED)
    sens.append({"variable": c, "records_without": a["n"], "chi2_without": a["chi2"], "v_without": a["cramers_v"],
                 "records_with": b["n"], "chi2_with": b["chi2"], "v_with": b["cramers_v"]})
sens = pd.DataFrame(sens).round(4)
sens.to_csv(TABLES / "05_sensitivity_complete_vs_filled.csv", index=False)
print("\nchi-square against injury, without and with the filled values:\n", sens.to_string(index=False))

# 5. Figure: how well does each method recover hidden values?
FIG = ROOT / "reports" / "figures"
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(3.4, 2.5))
colors = {"mode": "#BBBBBB", "knn": "#9AB3CF", "logistic": "#4C78A8"}
for j, method in enumerate(["mode", "knn", "logistic"]):
    for i, c in enumerate(["roadway_type", "sv_movement"]):
        m, s = summary.loc[(c, method), "mean"], summary.loc[(c, method), "std"]
        x = i + (j - 1) * 0.27
        ax.bar(x, 100 * m, width=0.25, color=colors[method], label=method if i == 0 else None)
        ax.errorbar(x, 100 * m, yerr=100 * s, color="black", lw=0.8, capsize=2)
        ax.text(x, 100 * m + 100 * s + 1.5, f"{100 * m:.0f}", ha="center", fontsize=6.5)
ax.set_xticks([0, 1], ["Road type", "Vehicle movement"])
ax.set_ylabel("Hidden values recovered (%)")
ax.set_ylim(0, 105)
ax.legend(handles=[Patch(color=colors[m], label=name) for m, name in
                   [("mode", "Most common value"), ("knn", "k-NN"), ("logistic", "Logistic regression")]],
          fontsize=6, frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(FIG / "05_imputation_accuracy.pdf")
fig.savefig(FIG / "05_imputation_accuracy.png", dpi=200)
