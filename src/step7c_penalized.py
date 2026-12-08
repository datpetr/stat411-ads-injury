"""Step 7.4: Ridge, Lasso and Elastic Net with nested cross-validation.

Outer folds: the 15 folds of 7.1. Inner folds: 5 folds inside each outer training part choose the penalty (C = 1 / lambda on a log grid)
and, for Elastic Net, the l1 ratio, by log-loss (best value and the one-standard-error value: the strongest penalty within 1 SE of the best).
Every column is z-scored inside the training part. Each of the 5 imputed sets is run separately; fold scores are averaged over the sets.
Input sets: Full (13 columns) and All candidates (21 columns). Baseline: the same model with no penalty.
Tables 7c_*.csv, figure step7_models/7c_paths.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

from step6_tools import SEED, TABLES
from step7_tools import FIGS7, SETS, cal_slope, corrected_t, holm, load, make_design, outer_folds

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
CGRID = np.logspace(-3, 1.5, 25)
NAMES = {"cp_2plus": "partner hit on 2+ areas", "ads_2plus": "ADS car hit on 2+ areas", "vehicle_age": "vehicle age", "night": "night", "operator_present": "operator present",
         "partner_group=other/unknown": "partner: other/unknown", "road_group=other": "road: other", "company_group=other": "company: other",
         "weather_group=other": "weather: other", "movement_group=other": "movement: other"}
L1 = {"Ridge": [0.0], "Lasso": [1.0], "Elastic Net": [0.1, 0.25, 0.5, 0.75, 0.9]}
INPUTS = ["Full", "All candidates"]
sets5 = load("train")
y = sets5[1].y.to_numpy()
folds = outer_folds(y)


def fit(x, yy, c, l1):
    """Penalised logistic fit on z-scored columns; c = np.inf means no penalty."""
    sc = StandardScaler().fit(x)
    m = LogisticRegression(C=c, l1_ratio=l1, solver="saga", max_iter=5000, tol=1e-5) if np.isfinite(c) else LogisticRegression(C=np.inf, max_iter=3000)
    return sc, m.fit(sc.transform(x), yy)


def predict(sc, m, x):
    return m.predict_proba(sc.transform(x))[:, 1]


def tune(x, yy, model):
    """Inner 5-fold search; returns the best (C, l1) and the one-SE (C, l1) by mean log-loss."""
    inner = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(x, yy))
    res = {}
    for l1 in L1[model]:
        ll = np.zeros((len(CGRID), 5))
        for j, c in enumerate(CGRID):
            for f, (a, b) in enumerate(inner):
                sc, m = fit(x[a], yy[a], c, l1)
                ll[j, f] = log_loss(yy[b], predict(sc, m, x[b]), labels=[0, 1])
        res[l1] = ll
    best = min(((ll.mean(1).min(), l1) for l1, ll in res.items()))
    l1b = best[1]
    mean, se = res[l1b].mean(1), res[l1b].std(1, ddof=1) / np.sqrt(5)
    jb = int(mean.argmin())
    j1 = int(np.where(mean <= mean[jb] + se[jb])[0].min())  # smallest C = strongest penalty within 1 SE
    return (CGRID[jb], l1b, jb), (CGRID[j1], l1b, j1)


def one_task(inp, m_imp, i):
    """One outer fold of one imputed set and one input set: all models, both selection rules, and the unpenalised baseline."""
    d = sets5[m_imp]
    a, b = folds[i]
    xa, xb = make_design(d.iloc[a], d.iloc[b], SETS[inp])
    cols = list(xa.columns)
    xa, xb = xa.to_numpy(), xb.to_numpy()
    ya, yb = y[a], y[b]
    rows = []

    def score(model, rule, c, l1, jedge):
        sc, m = fit(xa, ya, c, l1)
        p = predict(sc, m, xb)
        nz = (m.coef_[0] != 0)
        rows.append({"input": inp, "imputed set": m_imp, "fold": i, "model": model, "rule": rule, "C": c, "l1 ratio": l1, "grid edge": jedge,
                     "AUC": roc_auc_score(yb, p), "log-loss": log_loss(yb, p), "Brier": brier_score_loss(yb, p), "calibration slope": cal_slope(yb, p),
                     "nonzero columns": int(nz.sum()), "nonzero set": "|".join(np.array(cols)[nz])})

    score("No penalty", "-", np.inf, 0.0, "")
    for model in L1:
        (cb, lb, jb), (c1, l1_, j1) = tune(xa, ya, model)
        edge = "weakest penalty" if jb == len(CGRID) - 1 else ("strongest penalty" if jb == 0 else "")
        score(model, "best", cb, lb, edge)
        score(model, "one SE", c1, l1_, "weakest penalty" if j1 == len(CGRID) - 1 else ("strongest penalty" if j1 == 0 else ""))
    return rows


tasks = [(inp, m, i) for inp in INPUTS for m in sets5 for i in range(len(folds))]
out = Parallel(n_jobs=-1)(delayed(one_task)(*t) for t in tasks)
raw = pd.DataFrame([r for rows in out for r in rows])
raw.drop(columns="nonzero set").to_csv(TABLES / "7c_raw_scores.csv", index=False)

# fold scores averaged over the 5 imputed sets
key = ["input", "model", "rule", "fold"]
perfold = raw.groupby(key)[["AUC", "log-loss", "Brier", "calibration slope", "nonzero columns"]].mean().reset_index()
summ = perfold.groupby(["input", "model", "rule"])[["AUC", "log-loss", "Brier", "calibration slope", "nonzero columns"]].agg(["mean", "std"])
summ.columns = [f"{a} {b}" for a, b in summ.columns]
summ = summ.reset_index()
summ.round(4).to_csv(TABLES / "7c_cv_scores.csv", index=False)

# tests against the unpenalised model, per input set
rows = []
for inp in INPUTS:
    base = perfold[(perfold.input == inp) & (perfold.model == "No penalty")].set_index("fold")
    for (model, rule), g in perfold[(perfold.input == inp) & (perfold.model != "No penalty")].groupby(["model", "rule"]):
        g = g.set_index("fold")
        for metric in ["AUC", "log-loss"]:
            diff = (g[metric] - base[metric]).to_numpy()
            t, p = corrected_t(diff, 1098, 274)
            rows.append({"input": inp, "model": model, "rule": rule, "metric": metric, "mean difference (penalised - none)": diff.mean(), "corrected t": t, "p": p})
tt = pd.DataFrame(rows)
tt["Holm p (per input and metric)"] = tt.groupby(["input", "metric"]).p.transform(lambda s: holm(s.to_numpy()))
tt.round(4).to_csv(TABLES / "7c_cv_tests.csv", index=False)

# chosen settings, grid edges, and how often Lasso keeps each column
ch = raw[raw.model.isin(L1)].groupby(["input", "model", "rule"]).agg(**{"median C": ("C", "median"), "median l1 ratio": ("l1 ratio", "median"),
        "share of runs at an edge of the grid": ("grid edge", lambda s: (s != "").mean()), "mean nonzero columns": ("nonzero columns", "mean")}).reset_index()
ch.round(4).to_csv(TABLES / "7c_chosen.csv", index=False)
las = raw[(raw.model == "Lasso") & (raw.rule == "best")]
sel = []
for inp in INPUTS:
    g = las[las.input == inp]
    allc = list(make_design(sets5[1], sets5[1], SETS[inp])[0].columns)
    sel.append(pd.DataFrame({"input": inp, "column": allc, "share of runs with nonzero coefficient": [np.mean([c in s.split("|") for s in g["nonzero set"]]) for c in allc]}))
pd.concat(sel).round(3).to_csv(TABLES / "7c_lasso_selection.csv", index=False)

# coefficient paths on the whole training set (imputed set 1) and coefficients at the median chosen setting
d1 = sets5[1]
coefs = []
fig, axes = plt.subplots(2, 3, figsize=(18, 10), sharex=True)
for r, inp in enumerate(INPUTS):
    x, _ = make_design(d1, d1, SETS[inp])
    cols, xv = list(x.columns), x.to_numpy()
    for cidx, model in enumerate(L1):
        l1 = float(ch[(ch.input == inp) & (ch.model == model) & (ch.rule == "best")]["median l1 ratio"].iloc[0])
        cmed = float(ch[(ch.input == inp) & (ch.model == model) & (ch.rule == "best")]["median C"].iloc[0])
        path = np.array([fit(xv, y, c, l1)[1].coef_[0] for c in CGRID])
        ax = axes[r, cidx]
        top = set(np.argsort(-np.abs(path[-1]))[:4])
        for j in range(path.shape[1]):
            ax.plot(np.log10(CGRID), path[:, j], color=ORANGE if j in top else GREY, lw=1.6 if j in top else 1.0, zorder=3 if j in top else 2)
        # name every line: labels spread bottom-up so they do not overlap, with a thin leader to the line end
        order = np.argsort(path[-1])
        ys, low = [], -np.inf
        for j in order:
            low = max(path[-1, j], low + 0.052)
            ys.append(low)
        ys = np.array(ys) - np.mean(np.array(ys) - path[-1, order])  # centre the stack on the line ends
        x_end = np.log10(CGRID[-1])
        for j, yl in zip(order, ys):
            ax.annotate(NAMES.get(cols[j], cols[j].split("=")[-1]), (x_end, path[-1, j]), xytext=(x_end + 0.5, yl), fontsize=7.5, va="center",
                        color="k" if j in top else "#555555", fontweight="bold" if j in top else "normal", annotation_clip=False,
                        arrowprops={"arrowstyle": "-", "color": ORANGE if j in top else GREY, "lw": 0.6, "shrinkA": 0, "shrinkB": 0})
        ax.axvline(np.log10(cmed), color="k", lw=0.8, ls=":")
        ax.axhline(0, color="k", lw=0.5)
        ax.set_title(f"{model} ({inp})" + (f", l1 ratio {l1:g}" if model == "Elastic Net" else ""))
        if r == 1:
            ax.set_xlabel("log10 C (1 / penalty): weak penalty to the right")
        if cidx == 0:
            ax.set_ylabel("coefficient on z-scored columns")
        sc, m = fit(xv, y, cmed, l1)
        coefs.append(pd.DataFrame({"input": inp, "model": model, "C": cmed, "l1 ratio": l1, "column": cols, "coefficient (z-scored column)": m.coef_[0]}))
fig.text(0.5, 0.005, "dotted line: median penalty chosen in the inner folds; orange: the 4 largest coefficients", ha="center", fontsize=9)
fig.tight_layout(rect=(0, 0.02, 0.95, 1)); fig.savefig(FIGS7 / "7c_paths.png", dpi=150)
pd.concat(coefs).round(4).to_csv(TABLES / "7c_coefficients.csv", index=False)
print(summ.round(3).to_string()); print(ch.round(3).to_string()); print(tt[tt.p < 0.2].round(3).to_string())
