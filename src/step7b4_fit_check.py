"""Step 7.3c: where does the Full model fit the data and where not?

1. Observed against expected injuries by level of each feature, with out-of-fold risks (in-sample the dummies match by construction).
2. Terms left out of the model (other candidates, interactions): likelihood-ratio test of adding each, pooled over the 5 imputed sets.
3. Residuals by covariate pattern: deviance residuals against the fitted risk, the patterns with the largest Pearson residuals.
4. Discrimination: in-sample ROC against out-of-fold ROC.
Tables 7b_obs_exp.csv, 7b_added_terms.csv, 7b_patterns.csv, 7b_discrimination.csv; figure 7b_fit_check.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score, roc_curve

from step6_tools import TABLES
from step7_tools import FIGS7, SETS, firth, load, make_design, outer_folds

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
sets5 = load("train")
d1 = sets5[1]
y = d1.y.to_numpy()
n = len(y)
x1, _ = make_design(d1, d1, SETS["Full"])
b1, cov1, ll1, p_in = firth(x1, y)

# ---------- out-of-fold risks (first repeat, mean over the 5 imputed sets) ----------
folds = outer_folds(y)[:5]
oof = np.zeros((len(sets5), n))
for m, d in sets5.items():
    for a, b in folds:
        xa, xb = make_design(d.iloc[a], d.iloc[b], SETS["Full"])
        bb = firth(xa, d.y.to_numpy()[a])[0]
        oof[m - 1, b] = 1 / (1 + np.exp(-(bb[0] + xb.to_numpy() @ bb[1:])))
risk = oof.mean(0)

# ---------- 1. observed against expected by level ----------
d1 = d1.assign(age_band=pd.cut(d1.vehicle_age, [-1, 0, 1, 2, 4, 100], labels=["age 0", "age 1", "age 2", "age 3-4", "age 5+"]).astype(str))
rows = []
for f in ["partner_group", "road_group", "company_group", "ads_2plus", "cp_2plus", "night", "age_band"]:
    for lv, idx in d1.groupby(f).groups.items():
        i = np.asarray(idx)
        o, e, v = y[i].sum(), risk[i].sum(), (risk[i] * (1 - risk[i])).sum()
        rows.append({"feature": f, "level": lv, "records": len(i), "observed injured": int(o), "expected (out of fold)": e, "(O - E) / SE": (o - e) / np.sqrt(v),
                     "p": 2 * stats.norm.sf(abs(o - e) / np.sqrt(v))})
oe = pd.DataFrame(rows)
oe.round(3).to_csv(TABLES / "7b_obs_exp.csv", index=False)

# ---------- 2. terms left out ----------
base = [firth(make_design(d, d, SETS["Full"])[0], d.y.to_numpy())[2] for d in sets5.values()]
terms = {"weather group (2 columns)": lambda d: pd.get_dummies(d.weather_group, drop_first=True),
         "movement group (4 columns)": lambda d: pd.get_dummies(d.movement_group, drop_first=True),
         "operator present": lambda d: d[["operator_present"]],
         "log speed": lambda d: d[["log_speed"]],
         "old vehicle (2023 or older)": lambda d: d[["old_vehicle"]],
         "vulnerable road user x ADS contact 2+": lambda d: ((d.partner_group == "vulnerable road user") * d.ads_2plus).to_frame("i"),
         "vulnerable road user x partner contact 2+": lambda d: ((d.partner_group == "vulnerable road user") * d.cp_2plus).to_frame("i"),
         "vulnerable road user x night": lambda d: ((d.partner_group == "vulnerable road user") * d.night).to_frame("i"),
         "heavy vehicle x ADS contact 2+": lambda d: ((d.partner_group == "heavy vehicle") * d.ads_2plus).to_frame("i"),
         "Zoox x night": lambda d: ((d.company_group == "Zoox") * d.night).to_frame("i"),
         "ADS contact 2+ x partner contact 2+": lambda d: (d.ads_2plus * d.cp_2plus).to_frame("i")}
rows = []
for name, f in terms.items():
    st, ps = [], []
    for (m, d), l0 in zip(sets5.items(), base):
        x, _ = make_design(d, d, SETS["Full"])
        add = f(d).astype(float)
        add = add.loc[:, add.std() > 0]
        l = firth(np.column_stack([x.to_numpy(), add.to_numpy()]), d.y.to_numpy())[2]
        s = 2 * (l - l0); st.append(s); ps.append(stats.chi2.sf(s, add.shape[1]))
    rows.append({"added term": name, "extra columns": add.shape[1], "mean LR chi-square": np.mean(st), "median p": np.median(ps), "largest p": max(ps)})
at = pd.DataFrame(rows)
at = at[at["extra columns"] > 0].reset_index(drop=True)  # an interaction with no records (vulnerable road user x ADS contact 2+) is dropped
at["negative LR statistic = no gain"] = at["mean LR chi-square"] < 0
at["median p"] = np.where(at["mean LR chi-square"] < 0, 1.0, at["median p"])
o = np.argsort(at["median p"].to_numpy()); adj = np.maximum.accumulate((len(at) - np.arange(len(at))) * at["median p"].to_numpy()[o])
at.loc[o, "Holm p"] = np.minimum(adj, 1)  # Holm over the added terms, on the median p
at.round(4).to_csv(TABLES / "7b_added_terms.csv", index=False)

# ---------- 3. residuals by covariate pattern ----------
pat = x1.round(6).astype(str).agg("|".join, axis=1)
g = pd.DataFrame({"pat": pat, "y": y, "p": p_in}).groupby("pat").agg(nj=("y", "size"), yj=("y", "sum"), pj=("p", "mean"))
e = g.nj * g.pj
g["expected"] = e
g["Pearson residual"] = (g.yj - e) / np.sqrt(e * (1 - g.pj))
g["deviance residual"] = np.sign(g.yj - e) * np.sqrt(2 * (np.where(g.yj > 0, g.yj * np.log(np.maximum(g.yj, 1e-12) / e), 0) + np.where(g.nj - g.yj > 0, (g.nj - g.yj) * np.log(np.maximum(g.nj - g.yj, 1e-12) / (g.nj - e)), 0)))
first = d1.assign(pat=pat).groupby("pat").first()
g["description"] = [", ".join([f"{first.loc[i, 'partner_group']}", f"{first.loc[i, 'road_group']}", f"{first.loc[i, 'company_group']}", "ADS 2+" * int(first.loc[i, "ads_2plus"]), "partner 2+" * int(first.loc[i, "cp_2plus"]), "night" * int(first.loc[i, "night"])]).replace(", ,", ",").strip(", ") for i in g.index]
top = g.reindex(g["Pearson residual"].abs().sort_values(ascending=False).index).head(8).reset_index(drop=True)
top.round(3).to_csv(TABLES / "7b_patterns.csv", index=False)
share_big = float((g["Pearson residual"].abs() > 2).mean())

# ---------- 4. discrimination ----------
auc_in, auc_oof = roc_auc_score(y, p_in), roc_auc_score(y, risk)
pd.DataFrame([{"AUC in sample (Firth fit, set 1)": auc_in, "AUC out of fold (repeat 1, mean of 5 sets)": auc_oof, "patterns with |Pearson residual| > 2": f"{(g['Pearson residual'].abs() > 2).sum()} of {len(g)}",
               "largest |Pearson residual|": g["Pearson residual"].abs().max()}]).round(4).to_csv(TABLES / "7b_discrimination.csv", index=False)

# ---------- figure ----------
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw={"width_ratios": [1.25, 1, 1]})
lab = oe.level.astype(str) + np.where(oe.feature.isin(["ads_2plus", "cp_2plus", "night"]), " (" + oe.feature + ")", "")
yy = np.arange(len(oe))[::-1]
ax[0].axvspan(-2, 2, color="#eeeeee")
ax[0].scatter(oe["(O - E) / SE"], yy, s=18 + 2 * oe.records ** 0.5, color=np.where(oe["(O - E) / SE"].abs() > 2, ORANGE, GREY), zorder=3)
ax[0].set_yticks(yy); ax[0].set_yticklabels([f"{l} (n={r})" for l, r in zip(lab, oe.records)], fontsize=7.5)
ax[0].axvline(0, color="k", lw=0.8)
ax[0].set(xlabel="(observed - expected injuries) / SE, out of fold", title="Observed against expected, by level", xlim=(-3.5, 3.5))
ax[0].text(0, len(oe) - 0.3, "grey band: within 2 SE", ha="center", fontsize=8)
ax[1].scatter(g.pj, g["deviance residual"], s=10 + 6 * g.nj ** 0.5, color=np.where(g["deviance residual"].abs() > 2, ORANGE, GREY), alpha=0.8)
ax[1].axhline(0, color="k", lw=0.8)
ax[1].axhspan(-2, 2, color="#eeeeee", zorder=0)
ax[1].set(xlabel="fitted risk", ylabel="deviance residual", title=f"Residuals by covariate pattern ({len(g)} patterns)")
for nm, sc, col in [("in sample", p_in, ORANGE), ("out of fold", risk, GREY)]:
    fpr, tpr, _ = roc_curve(y, sc)
    ax[2].plot(fpr, tpr, color=col, lw=2, label=f"{nm}: AUC {roc_auc_score(y, sc):.2f}")
ax[2].plot([0, 1], [0, 1], color="k", lw=0.8, ls=":")
ax[2].set(xlabel="1 - specificity", ylabel="sensitivity", title="ROC curve of the Full model"); ax[2].legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(FIGS7 / "7b_fit_check.png", dpi=150)
print(oe.round(2).to_string()); print(at.round(3).to_string()); print(top.round(2).to_string()); print(pd.read_csv(TABLES / "7b_discrimination.csv").to_string())
