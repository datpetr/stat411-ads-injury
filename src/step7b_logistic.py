"""Step 7.2 and 7.3: logistic regression, base fits, nested-CV scores of the input sets, and assumption checks.

7.2: fits on the whole training set in the 5 imputed sets (Rubin's rules); odds ratios; likelihood-ratio tests of nested sets;
     15-fold CV scores (5 x 3, same folds as 7.1) of the unpenalised model on each set, compared with the corrected t-test.
7.3: separation, linearity of vehicle age (Box-Tidwell, spline, empirical logit), influence (Cook, DFBETAS), Hosmer-Lemeshow, Stukel, calibration.
Tables 7b_*.csv, figures step7_models/7b_*.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

from step6_tools import SEED, TABLES
from step7_tools import FIGS7, SETS, cal_slope, corrected_t, holm, load, make_design, outer_folds

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
sets5 = load("train")
d1 = sets5[1]
y = d1.y.to_numpy()


def fit(x, yy):
    return sm.Logit(yy, sm.add_constant(x)).fit(disp=0, maxiter=200)


# ================= 7.2 base fits, pooled over the 5 imputed sets =================
def pooled(cols):
    est, var = [], []
    for m in sets5:
        x, _ = make_design(sets5[m], sets5[m], cols)
        r = fit(x, sets5[m].y.to_numpy())
        est.append(r.params); var.append(r.bse ** 2)
    est, var = pd.concat(est, axis=1), pd.concat(var, axis=1)
    q, w, b = est.mean(1), var.mean(1), est.var(1, ddof=1)
    t = w + (1 + 1 / est.shape[1]) * b
    df = (est.shape[1] - 1) * (1 + w / ((1 + 1 / est.shape[1]) * b)) ** 2
    se = np.sqrt(t)
    crit = stats.t.ppf(0.975, df)
    return pd.DataFrame({"OR": np.exp(q), "low": np.exp(q - crit * se), "high": np.exp(q + crit * se), "p": 2 * stats.t.sf(abs(q / se), df)})


rows = []
for name in ["Full", "No exploratory", "BIC"]:
    p = pooled(SETS[name]).drop("const")
    p.insert(0, "set", name)
    rows.append(p)
orr = pd.concat(rows)
# crude (one feature at a time) odds ratios for comparison with the adjusted ones
x_full, _ = make_design(d1, d1, SETS["Full"])
crude = {}
for c in x_full.columns:
    r = fit(x_full[[c]], y)
    crude[c] = float(np.exp(r.params[c]))
orr["crude OR (set 1)"] = [crude.get(i) for i in orr.index]
orr.round(3).to_csv(TABLES / "7b_odds_ratios.csv")

# likelihood-ratio tests of nested sets, per imputed set; median p and mean statistic
pairs = [("BIC", "No exploratory"), ("No exploratory", "Full"), ("BIC", "Full")]
lr = []
for small, big in pairs:
    st, dfs, ps = [], [], []
    for m in sets5:
        xs, _ = make_design(sets5[m], sets5[m], SETS[small]); xb, _ = make_design(sets5[m], sets5[m], SETS[big])
        yy = sets5[m].y.to_numpy()
        a, b = fit(xs, yy), fit(xb, yy)
        s = 2 * (b.llf - a.llf); k = xb.shape[1] - xs.shape[1]
        st.append(s); dfs.append(k); ps.append(stats.chi2.sf(s, k))
    lr.append({"smaller set": small, "larger set": big, "extra columns": dfs[0], "mean LR chi-square": np.mean(st), "median p over 5 sets": np.median(ps), "largest p": max(ps)})
pd.DataFrame(lr).round(4).to_csv(TABLES / "7b_lr_tests.csv", index=False)
# single-feature LR tests: does ADS contact 2+ and night each earn a place in Full?
single = []
for drop in ["ads_2plus", "night", "road_group", "vehicle_age"]:
    cols = [c for c in SETS["Full"] if c != drop]
    st, ps = [], []
    for m in sets5:
        xs, _ = make_design(sets5[m], sets5[m], cols); xb, _ = make_design(sets5[m], sets5[m], SETS["Full"])
        yy = sets5[m].y.to_numpy()
        s = 2 * (fit(xb, yy).llf - fit(xs, yy).llf); k = xb.shape[1] - xs.shape[1]
        st.append(s); ps.append(stats.chi2.sf(s, k))
    single.append({"feature dropped from Full": drop, "mean LR chi-square": np.mean(st), "median p over 5 sets": np.median(ps), "largest p": max(ps)})
pd.DataFrame(single).round(4).to_csv(TABLES / "7b_lr_single.csv", index=False)

# nested-CV style scores: unpenalised logistic on each set, 15 outer folds, every imputed set, averaged over the sets
folds = outer_folds(y)
score_rows, oof = [], {k: np.zeros((len(sets5), len(y))) for k in SETS}
for name, cols in SETS.items():
    if name == "All candidates":
        continue
    for m, d in sets5.items():
        for i, (a, b) in enumerate(folds):
            xa, xb = make_design(d.iloc[a], d.iloc[b], cols)
            clf = LogisticRegression(penalty=None, max_iter=2000).fit(xa, y[a])
            pr = clf.predict_proba(xb)[:, 1]
            if i < 5:
                oof[name][m - 1, b] = pr  # first repeat gives one out-of-fold risk per record
            score_rows.append({"set": name, "imputed set": m, "fold": i, "AUC": roc_auc_score(y[b], pr), "log-loss": log_loss(y[b], pr), "Brier": brier_score_loss(y[b], pr),
                               "calibration slope": cal_slope(y[b], pr)})
sc = pd.DataFrame(score_rows)
perfold = sc.groupby(["set", "fold"])[["AUC", "log-loss", "Brier", "calibration slope"]].mean().reset_index()  # average over the 5 imputed sets
summ = perfold.groupby("set")[["AUC", "log-loss", "Brier", "calibration slope"]].agg(["mean", "std"])
summ.columns = [f"{a} {b}" for a, b in summ.columns]
summ.round(4).to_csv(TABLES / "7b_cv_scores.csv")
auc = perfold.pivot(index="fold", columns="set", values="AUC")
tt = []
for a_, b_ in [("Full", "BIC"), ("Full", "No exploratory"), ("No exploratory", "BIC")]:
    t, p = corrected_t((auc[a_] - auc[b_]).to_numpy(), 1098, 274)
    tt.append({"A": a_, "B": b_, "mean AUC A - B": (auc[a_] - auc[b_]).mean(), "corrected t": t, "p": p})
tt = pd.DataFrame(tt); tt["Holm p"] = holm(tt.p)
tt.round(4).to_csv(TABLES / "7b_cv_tests.csv", index=False)
print(summ.round(3).to_string()); print(tt.round(3).to_string()); print(pd.DataFrame(lr).round(4).to_string()); print(pd.DataFrame(single).round(4).to_string())
print(orr.round(2).to_string())
