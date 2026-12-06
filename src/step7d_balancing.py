"""Step 7.5 and 7.6: imbalanced against balanced fits, in nested cross-validation (Full set, 13 columns).

Models: no penalty, Ridge, Lasso, Elastic Net. Versions: imbalanced, class weights (cost-sensitive), SMOTE-NC, ROSE.
Outer folds: the 15 folds of 7.1; each of the 5 imputed sets run separately, fold scores averaged over the sets.
Inner folds (5) choose, by mean AUC: C, the l1 ratio (Elastic Net) and the sampling ratio (SMOTE-NC, ROSE: minority / majority after sampling),
then the label threshold by Youden's J on the pooled inner out-of-fold probabilities. Resampling is applied to training parts only.
All columns are z-scored inside the training part (0/1 dummies and vehicle age; resampling happens before scaling).
Tables 7d_*.csv, figure step7_models/7d_versions.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTENC
from joblib import Parallel, delayed
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss, cohen_kappa_score, f1_score, log_loss, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

from step6_tools import SEED, TABLES
from step7_tools import FIGS7, SETS, cal_slope, corrected_t, holm, load, make_design, outer_folds

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
CGRID = np.logspace(-2.5, 1, 8)
RATIOS = [0.25, 0.5, 1.0]
MODELS = {"No penalty": [(np.inf, 0.0)], "Ridge": [(c, 0.0) for c in CGRID], "Lasso": [(c, 1.0) for c in CGRID],
          "Elastic Net": [(c, l) for c in CGRID for l in (0.1, 0.5)]}
VERSIONS = ["Imbalanced", "Class weights", "SMOTE-NC", "ROSE"]
sets5 = load("train")
y_all = sets5[1].y.to_numpy()
folds = outer_folds(y_all)


def rose(x, yy, ratio, seed):
    """ROSE: smoothed bootstrap of both classes to the original size with minority / majority = ratio; Gaussian noise on vehicle age only
    (bandwidth as in the R package ROSE), 0/1 columns copied unchanged."""
    rng = np.random.default_rng(seed)
    n1 = int(round(len(yy) * ratio / (1 + ratio)))
    xs, ys = [], []
    for cls, size in [(0, len(yy) - n1), (1, n1)]:
        g = x[yy == cls]
        pick = g[rng.integers(0, len(g), size)].copy()
        h = (4 / (3 * len(g))) ** (1 / 5)
        pick[:, AGE] += rng.normal(0, h * g[:, AGE].std(ddof=1), size)
        xs.append(pick); ys.append(np.full(size, cls))
    return np.vstack(xs), np.concatenate(ys)


def resample(version, x, yy, ratio, seed):
    if version == "SMOTE-NC":
        return SMOTENC(categorical_features=CAT, sampling_strategy=ratio, k_neighbors=5, random_state=seed).fit_resample(x, yy)
    if version == "ROSE":
        return rose(x, yy, ratio, seed)
    return x, yy


def fit_predict(version, c, l1, ratio, xa, ya, xb, seed):
    xr, yr = resample(version, xa, ya, ratio, seed)
    sc = StandardScaler().fit(xr)
    w = "balanced" if version == "Class weights" else None
    m = (LogisticRegression(C=c, l1_ratio=l1, solver="saga", max_iter=3000, tol=1e-4, class_weight=w) if np.isfinite(c)
         else LogisticRegression(C=np.inf, max_iter=2000, class_weight=w))
    m.fit(sc.transform(xr), yr)
    return m.predict_proba(sc.transform(xb))[:, 1]


def tune(version, model, xa, ya):
    """Inner 5-fold search by mean AUC; returns the best (C, l1, ratio), its pooled inner out-of-fold probabilities and the Youden threshold."""
    inner = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(xa, ya))
    ratios = RATIOS if version in ("SMOTE-NC", "ROSE") else [None]
    best = (-1, None, None)
    for r in ratios:
        for c, l1 in MODELS[model]:
            oof, aucs = np.zeros(len(ya)), []
            for a, b in inner:
                oof[b] = fit_predict(version, c, l1, r, xa[a], ya[a], xa[b], SEED)
                aucs.append(roc_auc_score(ya[b], oof[b]))
            if np.mean(aucs) > best[0]:
                best = (np.mean(aucs), (c, l1, r), oof)
    fpr, tpr, thr = roc_curve(ya, best[2])
    return best[1], float(thr[np.argmax(tpr - fpr)]), best[0]


def one_task(m_imp, i):
    d = sets5[m_imp]
    a, b = folds[i]
    xa, xb = make_design(d.iloc[a], d.iloc[b], SETS["Full"])
    global AGE, CAT
    AGE = list(xa.columns).index("vehicle_age")
    CAT = [j for j in range(xa.shape[1]) if j != AGE]
    xa, xb, ya, yb = xa.to_numpy(), xb.to_numpy(), y_all[a], y_all[b]
    rows, labels = [], []
    for model in MODELS:
        for version in VERSIONS:
            (c, l1, r), thr, inner_auc = tune(version, model, xa, ya)
            p = fit_predict(version, c, l1, r, xa, ya, xb, SEED)
            lab = (p >= thr).astype(int)
            lab5 = (p >= 0.5).astype(int)
            tp, fn = ((lab == 1) & (yb == 1)).sum(), ((lab == 0) & (yb == 1)).sum()
            tn, fp = ((lab == 0) & (yb == 0)).sum(), ((lab == 1) & (yb == 0)).sum()
            rows.append({"imputed set": m_imp, "fold": i, "model": model, "version": version, "C": c, "l1 ratio": l1, "sampling ratio": r if r else np.nan,
                         "threshold": thr, "inner AUC": inner_auc, "AUC": roc_auc_score(yb, p), "average precision": average_precision_score(yb, p),
                         "Brier": brier_score_loss(yb, p), "calibration slope": cal_slope(yb, p), "sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp),
                         "balanced accuracy": balanced_accuracy_score(yb, lab), "kappa": cohen_kappa_score(yb, lab), "F1": f1_score(yb, lab, zero_division=0),
                         "sensitivity at 0.5": ((lab5 == 1) & (yb == 1)).sum() / yb.sum(), "specificity at 0.5": ((lab5 == 0) & (yb == 0)).sum() / (yb == 0).sum(),
                         "share called injured": lab.mean()})
            if m_imp == 1 and i < 5:
                labels.append(pd.DataFrame({"record": b, "y": yb, "model": model, "version": version, "label": lab}))
    return rows, labels


if __name__ == "__main__":
    out = Parallel(n_jobs=-1)(delayed(one_task)(m, i) for m in sets5 for i in range(len(folds)))
    raw = pd.DataFrame([r for rows, _ in out for r in rows])
    raw.to_csv(TABLES / "7d_raw_scores.csv", index=False)
    lab = pd.concat([l for _, ls in out for l in ls])
    lab.to_csv(TABLES / "7d_labels_set1_repeat1.csv", index=False)

    metrics = ["AUC", "average precision", "Brier", "calibration slope", "sensitivity", "specificity", "balanced accuracy", "kappa", "F1", "sensitivity at 0.5",
               "specificity at 0.5", "share called injured"]
    perfold = raw.groupby(["model", "version", "fold"])[metrics + ["threshold", "sampling ratio"]].mean().reset_index()
    summ = perfold.groupby(["model", "version"])[metrics + ["threshold", "sampling ratio"]].agg(["mean", "std"])
    summ.columns = [f"{a} {b}" for a, b in summ.columns]
    summ = summ.reset_index()
    summ.round(4).to_csv(TABLES / "7d_scores.csv", index=False)

    # tests: each balanced version against the imbalanced one, per model: AUC (corrected t) and labels (McNemar on set 1, first repeat)
    rows = []
    for model in MODELS:
        base = perfold[(perfold.model == model) & (perfold.version == "Imbalanced")].set_index("fold")
        lb = lab[(lab.model == model) & (lab.version == "Imbalanced")].set_index("record")
        for v in VERSIONS[1:]:
            g = perfold[(perfold.model == model) & (perfold.version == v)].set_index("fold")
            t, p_auc = corrected_t((g["AUC"] - base["AUC"]).to_numpy(), 1098, 274)
            lv = lab[(lab.model == model) & (lab.version == v)].set_index("record")
            wrong_b, wrong_v = (lb.label != lb.y), (lv.label.reindex(lb.index) != lb.y)
            n01, n10 = int((~wrong_b & wrong_v).sum()), int((wrong_b & ~wrong_v).sum())
            p_mc = stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
            rows.append({"model": model, "version": v, "AUC difference": (g["AUC"] - base["AUC"]).mean(), "AUC corrected t": t, "AUC p": p_auc,
                         "records right only imbalanced": n01, "records right only balanced": n10, "McNemar p": p_mc})
    tt = pd.DataFrame(rows)
    tt["AUC Holm p"], tt["McNemar Holm p"] = holm(tt["AUC p"].to_numpy()), holm(tt["McNemar p"].to_numpy())
    tt.round(4).to_csv(TABLES / "7d_tests.csv", index=False)

    # figure: dot plot, one row per model and version
    order = [(m, v) for v in VERSIONS for m in MODELS]
    fig, ax = plt.subplots(1, 4, figsize=(15, 6.4), sharey=True)
    for k, (col, ttl) in enumerate([("AUC", "AUC"), ("calibration slope", "Calibration slope (ideal 1)"), ("sensitivity", "Sensitivity at the Youden threshold"),
                                    ("specificity", "Specificity at the Youden threshold")]):
        for j, (m, v) in enumerate(order[::-1]):
            r = summ[(summ.model == m) & (summ.version == v)].iloc[0]
            ax[k].errorbar(r[f"{col} mean"], j, xerr=r[f"{col} std"], fmt="o", color=ORANGE if v == "Imbalanced" else GREY, ecolor="#d0d0d0", capsize=2)
        ax[k].set_title(ttl)
        if col == "calibration slope":
            ax[k].axvline(1, color="k", lw=0.7, ls=":")
        if col == "AUC":
            ax[k].set_yticks(range(len(order))); ax[k].set_yticklabels([f"{v}, {m}" for m, v in order[::-1]], fontsize=8)
    fig.suptitle("Balanced against imbalanced fits, Full set, nested cross-validation (dot = mean of 15 folds, bar = 1 SD; orange = imbalanced)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(FIGS7 / "7d_versions.png", dpi=150)
    print(summ[["model", "version", "AUC mean", "calibration slope mean", "sensitivity mean", "specificity mean", "balanced accuracy mean", "kappa mean", "F1 mean", "sampling ratio mean"]].round(3).to_string())
    print(tt.round(3).to_string())
