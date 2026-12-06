"""Step 6g: figures of the filter and the wrapper results (training set). Files step6_features/6g_filter.png, 6g_wrapper.png."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from step6_tools import FIGS, TABLES

plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11, "figure.titlesize": 12})
DARK, LIGHT = "#444444", "#c8c8c8"
flt = pd.read_csv(TABLES / "6d_filter.csv").set_index("feature")
cols = pd.read_csv(TABLES / "6d_filter_columns.csv")
tab = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
order = flt.sort_values("strength (V or |r|)").index

# ---------- filter ----------
mi_ratio = cols.assign(r=cols["mutual information"] / cols["MI 95th percentile of shuffled labels"]).groupby("feature").r.max()
p_best = flt[["chi-square Holm p (smallest column)", "ANOVA F Holm p (smallest column)"]].min(axis=1)
fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
axes[0].barh(range(len(order)), -np.log10(p_best.loc[order].clip(lower=1e-6)), color=[DARK if p_best[f] < 0.05 else LIGHT for f in order])
axes[0].axvline(-np.log10(0.05), color="k", ls="--", lw=1); axes[0].text(-np.log10(0.05) + 0.05, -0.8, "Holm p = 0.05", fontsize=8.5)
axes[0].set_xlabel("-log10 of the Holm p\n(smaller of chi-square and ANOVA F)"); axes[0].set_title("Chi-square and ANOVA F")
axes[1].barh(range(len(order)), mi_ratio.loc[order], color=[DARK if mi_ratio[f] > 1 else LIGHT for f in order])
axes[1].axvline(1, color="k", ls="--", lw=1); axes[1].text(1.03, -0.8, "chance level", fontsize=8.5)
axes[1].set_xlabel("mutual information / its chance level\n(95th percentile of shuffled labels)"); axes[1].set_title("Mutual information")
axes[2].barh(range(len(order)), flt.loc[order, "strength (V or |r|)"], color=[DARK if flt.loc[f, "filter keeps"] else LIGHT for f in order])
axes[2].set_xlabel("Cramer's V or |r| with injury"); axes[2].set_title("Strength of the link")
axes[0].set_yticks(range(len(order))); axes[0].set_yticklabels([f.replace("_", " ") for f in order])
for ax in axes[1:]:
    ax.tick_params(left=False)
fig.suptitle("Filter on the training set: dark = passes, light = does not; a feature survives if it passes chi-square/ANOVA or mutual information")
fig.tight_layout(); fig.savefig(FIGS / "6g_filter.png", dpi=150); plt.close(fig)

# ---------- wrapper ----------
meths = ["AIC", "BIC", "RFECV"]
shares = tab[[f"{m} share of 5 sets" for m in meths]].values
fig, ax = plt.subplots(figsize=(7.4, 4.6))
feats = list(tab.sort_values(["wrapper votes (of 3)", "strength (V or |r|)"]).index)
ax.imshow(np.array([[tab.loc[f, f"{m} share of 5 sets"] for m in meths] for f in feats]), cmap="Greys", vmin=0, vmax=1.3, aspect="auto")
for i, f in enumerate(feats):
    for j, m in enumerate(meths):
        v = tab.loc[f, f"{m} share of 5 sets"]
        ax.text(j, i, f"{v:.0%}" + ("\n(set 1: yes)" if tab.loc[f, m] else "\n(set 1: no)"), ha="center", va="center", fontsize=8,
                color="white" if v > 0.6 else "black")
ax.set_xticks(range(3)); ax.set_xticklabels(["backward AIC", "backward BIC", "RFECV (AUC)"])
labels = [f.replace("_", " ") + ("  [fixed]" if tab.loc[f, "fixed"] else "") + ("  [filter: out]" if not tab.loc[f, "filter keeps"] and not tab.loc[f, "fixed"] else "") for f in feats]
ax.set_yticks(range(len(feats))); ax.set_yticklabels(labels)
ax.set_title("Wrapper: share of the 5 imputed sets\nin which each method keeps the feature", fontsize=10.5)
fig.tight_layout(); fig.savefig(FIGS / "6g_wrapper.png", dpi=150); plt.close(fig)
