"""Step 6h: Boruta (package `boruta`, BorutaPy) on the training set, all 10 candidate features.

Random forest (depth 5, balanced class weights), 100 rounds, alpha 0.05, shadow = shuffled copy of every column.
Run on the 5 imputed training sets. Tables 6h_*.csv, figure step6_features/6h_boruta.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from boruta import BorutaPy
from sklearn.ensemble import RandomForestClassifier

from feature_tools import design, groups_of, references
from step6_tools import DATA, FIGS, SEED, TABLES

warnings.filterwarnings("ignore")
FEATS = pd.read_csv(TABLES / "6b_candidates.csv").feature.tolist()
trall = pd.read_csv(DATA / "step6_features_train.csv")

rows = []
for k in sorted(trall.imp.unique()):
    d = trall[trall.imp == k].reset_index(drop=True)
    x = design(d, FEATS, references(d)).astype(float)
    rf = RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=5, class_weight="balanced_subsample", n_jobs=-1, random_state=SEED + k)
    b = BorutaPy(rf, n_estimators="auto", max_iter=100, alpha=0.05, perc=100, random_state=SEED + k, verbose=0)
    b.fit(x.to_numpy(), d.y.to_numpy())
    status = np.where(b.support_, "confirmed", np.where(b.support_weak_, "tentative", "rejected"))
    rows.append(pd.DataFrame({"set": k, "column": x.columns, "feature": groups_of(x.columns), "decision": status, "rank": b.ranking_}))
cols = pd.concat(rows)
cols[cols.set == 1].to_csv(TABLES / "6h_boruta_columns.csv", index=False)

feat = (cols.assign(conf=cols.decision == "confirmed", tent=cols.decision == "tentative").groupby(["set", "feature"])
        .agg(conf=("conf", "any"), tent=("tent", "any")).reset_index())
summary = feat.groupby("feature").agg(**{"confirmed in sets (of 5)": ("conf", "sum"), "tentative in sets (of 5)": ("tent", "sum")}).loc[FEATS]
s1 = feat[feat.set == 1].set_index("feature")
summary["set 1: confirmed"], summary["set 1: tentative"] = s1.conf, s1.tent
filt = pd.read_csv(TABLES / "6d_filter.csv").set_index("feature")["filter keeps"]
wrap = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
summary["filter keeps"], summary["wrapper votes (of 3)"], summary["in the selected set"] = filt, wrap["wrapper votes (of 3)"], wrap["selected"]
summary.to_csv(TABLES / "6h_boruta_features.csv")

# ---------- figure: confirmed share of the 5 sets per feature, beside the filter and wrapper verdicts ----------
order = summary.sort_values(["confirmed in sets (of 5)", "wrapper votes (of 3)"]).index
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.barh(range(len(order)), summary.loc[order, "confirmed in sets (of 5)"] / 5, color="#444444", label="confirmed")
ax.barh(range(len(order)), summary.loc[order, "tentative in sets (of 5)"] / 5, left=summary.loc[order, "confirmed in sets (of 5)"] / 5, color="#aaaaaa", label="tentative")
for i, f in enumerate(order):  # an empty row is a result, not missing data
    if summary.loc[f, "confirmed in sets (of 5)"] == 0 and summary.loc[f, "tentative in sets (of 5)"] == 0:
        ax.text(0.01, i, "rejected in all 5", va="center", fontsize=9, color="#555555")
ax.set_yticks(range(len(order)))
ax.set_yticklabels([f.replace("_", " ") + ("   (filter: out)" if not filt[f] else "") for f in order])
ax.set_xlim(0, 1); ax.set_xlabel("share of the 5 imputed sets in which Boruta\nconfirms any column of the feature")
if summary["tentative in sets (of 5)"].sum():  # legend only when there is a second kind of bar
    ax.legend(frameon=False, loc="lower right")
ax.set_title("Boruta on the training set, all 10 candidate features")
fig.tight_layout(); fig.savefig(FIGS / "6h_boruta.png", dpi=150); plt.close(fig)

pd.set_option("display.width", 220, "display.max_columns", 30)
print(cols[cols.set == 1][["column", "decision", "rank"]].to_string(index=False)); print(summary.to_string())
