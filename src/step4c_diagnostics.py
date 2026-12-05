"""Step 4c: MICE diagnostics: convergence (trace), observed against imputed values, accuracy on masked known values."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "step4_imputation"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10,
                     "axes.titlesize": 11, "figure.titlesize": 12})
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present", "injury"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
NAMES = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "ADS movement",
         "reporting_entity": "Company", "weather": "Weather", "operator_present": "Operator present",
         "injury": "Injury", "speed_mph": "Speed (mph)", "model_year": "Model year", "hour": "Hour",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas"}
BLUE, ORANGE = "#1f77b4", "#ff7f0e"

gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
imp = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
trace = pd.read_csv(TABLES / "4b_mice_trace.csv")
M = imp["imp"].nunique()

# 1. Trace plot: mean (numbers) or share of the most common level (categories) of the imputed values
fig, axes = plt.subplots(3, 4, figsize=(13, 8.5))
for ax, c in zip(axes.flat, CATS + NUMS):
    t = trace[trace.variable == c]
    for _, g in t.groupby("imp"):
        ax.plot(g.iteration, g.statistic, lw=0.8, alpha=0.6)
    ax.set_title(NAMES[c])
    ax.set_xlabel("iteration")
    ax.set_ylabel("mean" if c in NUMS else "share of most common level")
fig.suptitle(f"MICE convergence: one line per imputed data set ({M} sets, MAR)")
fig.tight_layout()
fig.savefig(FIG / "4c_trace.png", dpi=150)
plt.close(fig)

# 2. Observed against imputed values, per variable
miss = gaps.set_index("report_id")[CATS + NUMS].isna()
rows, fig, axes = [], *plt.subplots(3, 4, figsize=(14, 10))
for ax, c in zip(axes.flat, CATS + NUMS):
    obs = gaps[c].dropna()
    ids = miss.index[miss[c]]
    im = imp.loc[imp.report_id.isin(ids), c]
    row = {"variable": NAMES[c], "missing": len(ids)}
    if c in CATS:
        levels = obs.value_counts().index
        top = levels[:5]
        so = obs.where(obs.isin(top), "other").value_counts(normalize=True)
        si = im.where(im.isin(top), "other").value_counts(normalize=True)
        tab = pd.DataFrame({"observed": so, "imputed": si}).fillna(0)
        x = np.arange(len(tab))
        ax.bar(x - 0.2, tab.observed, 0.4, color=BLUE, label="observed")
        ax.bar(x + 0.2, tab.imputed, 0.4, color=ORANGE, label="imputed")
        ax.set_xticks(x, [str(s)[:20] for s in tab.index], rotation=40, ha="right")
        ax.set_ylabel("share")
        ps, vs = [], []
        for _, g in imp[imp.report_id.isin(ids)].groupby("imp"):  # one test per imputed set, median p
            counts = pd.crosstab(np.r_[np.zeros(len(obs)), np.ones(len(g))],
                                 np.r_[obs.where(obs.isin(top), "other"), g[c].where(g[c].isin(top), "other")])
            chi = stats.chi2_contingency(counts, correction=False)[0]
            ps.append(stats.chi2_contingency(counts)[1])
            vs.append(np.sqrt(chi / counts.values.sum() / (min(counts.shape) - 1)))
        p = np.median(ps)
        row.update({"test": "chi-square (median of sets)", "p_value": p, "Cramers_V_or_diff": np.median(vs)})
    else:
        o, i = obs.astype(float), im.astype(float)
        if c == "speed_mph":
            bins = np.arange(0, o.max() + 5, 5)
            ax.hist(o, bins, density=True, alpha=0.6, color=BLUE, label="observed")
            ax.hist(i, bins, density=True, alpha=0.6, color=ORANGE, label="imputed")
            ax.set_ylabel("density")
        else:  # few values: one bar per value
            vals = np.sort(np.union1d(o.unique(), i.unique()))
            so = o.value_counts(normalize=True).reindex(vals, fill_value=0)
            si = i.value_counts(normalize=True).reindex(vals, fill_value=0)
            ax.bar(vals - 0.2, so, 0.4, color=BLUE, label="observed")
            ax.bar(vals + 0.2, si, 0.4, color=ORANGE, label="imputed")
            ax.set_ylabel("share")
        p = np.median([stats.ks_2samp(o, g[c].astype(float)).pvalue
                       for _, g in imp[imp.report_id.isin(ids)].groupby("imp")])
        row.update({"test": "KS (median of sets)", "p_value": p, "Cramers_V_or_diff": i.mean() - o.mean(),
                    "mean_observed": o.mean(), "mean_imputed": i.mean(), "sd_observed": o.std(), "sd_imputed": i.std()})
    ax.set_title(f"{NAMES[c]} (p = {p:.2g})")
    rows.append(row)
axes.flat[0].legend(fontsize=8.5)
fig.suptitle(f"Observed values against imputed values (all {M} imputed sets, MAR)")
fig.tight_layout()
fig.savefig(FIG / "4c_observed_vs_imputed.png", dpi=150)
plt.close(fig)
before_after = pd.DataFrame(rows)
before_after.to_csv(TABLES / "4c_observed_vs_imputed.csv", index=False)

# 3. Accuracy on the masked known values (the true value is kept in the mask file)
mask = pd.read_csv(DATA / "missing_mask_current.csv", keep_default_na=False)
acc = []
for c, g in mask.groupby("column"):
    true = g.set_index("report_id")["true_value"]
    known = gaps[c].dropna()
    pred = imp[imp.report_id.isin(true.index)].set_index("report_id")[[c, "imp"]]
    if c in CATS:
        hit = (pred[c] == true.reindex(pred.index)).mean()
        base = (true == known.mode()[0]).mean()
        acc.append({"variable": NAMES[c], "masked": len(g), "measure": "share correct (guess = mode)",
                    "MICE": hit, "simple guess": base})
    else:
        err = (pred[c].astype(float) - true.astype(float).reindex(pred.index)).abs().mean()
        base = (true.astype(float) - known.astype(float).median()).abs().mean()
        acc.append({"variable": NAMES[c], "masked": len(g), "measure": "mean absolute error (guess = median)",
                    "MICE": err, "simple guess": base})
accuracy = pd.DataFrame(acc)
accuracy.to_csv(TABLES / "4c_mask_accuracy.csv", index=False)

with pd.option_context("display.width", 180, "display.float_format", "{:.3f}".format):
    print(before_after.to_string(index=False))
    print()
    print(accuracy.to_string(index=False))
