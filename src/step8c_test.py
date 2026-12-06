"""Step 8.3: score the test part once with the fixed models of 8.2. Run once; predictions are saved so 8.4 does not rescore.

Probability = mean over the 5 imputed test sets (each scored by the model fitted on the same imputed training set).
Label = probability >= the pooled training threshold. Metrics: AUC with DeLong interval, sensitivity and specificity with Wilson intervals,
other metrics with 2,000 bootstrap samples of the test records (seed 411, the same samples for every model).
Tables 8c_test_predictions.csv, 8c_test_scores.csv.
"""
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import average_precision_score, balanced_accuracy_score, brier_score_loss, cohen_kappa_score, f1_score, roc_auc_score
from statsmodels.stats.proportion import proportion_confint

from step6_tools import DATA, SEED, TABLES
from step7_tools import cal_slope, load

warnings.filterwarnings("ignore")


def delong_var(y, p):
    """AUC and its DeLong variance (structural components of Sun and Xu)."""
    pos, neg = p[y == 1], p[y == 0]
    m, n = len(pos), len(neg)
    gt = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    auc = gt.mean()
    v10, v01 = gt.mean(1), gt.mean(0)
    return auc, np.var(v10, ddof=1) / m + np.var(v01, ddof=1) / n


def metrics(y, p, thr):
    lab = (p >= thr).astype(int)
    return {"kappa": cohen_kappa_score(y, lab), "F1": f1_score(y, lab, zero_division=0), "balanced accuracy": balanced_accuracy_score(y, lab),
            "average precision": average_precision_score(y, p), "Brier": brier_score_loss(y, p), "calibration slope": cal_slope(y, p)}


if __name__ == "__main__":
    store = joblib.load(DATA / "step8_models.joblib")
    models, thr = store["models"], store["pooled threshold"]
    test = load("test")
    ids = test[1].report_id.to_numpy()
    y = test[1].y.to_numpy()
    assert all((t.report_id.to_numpy() == ids).all() for t in test.values())
    names = list(thr)
    prob = {nm: np.mean([models[(nm, m)].predict(test[m]) for m in test], axis=0) for nm in names}
    pred = pd.DataFrame({"report_id": ids, "y": y})
    for nm in names:
        pred[f"p: {nm}"] = prob[nm]
        pred[f"label: {nm}"] = (prob[nm] >= thr[nm]).astype(int)
    pred.to_csv(TABLES / "8c_test_predictions.csv", index=False)

    rng = np.random.default_rng(SEED)
    boots = [rng.integers(0, len(y), len(y)) for _ in range(2000)]
    rows = []
    for nm in names:
        p, t = prob[nm], thr[nm]
        lab = (p >= t).astype(int)
        auc, var = delong_var(y, p)
        z = stats.norm.ppf(0.975)
        tp, fn = int(((lab == 1) & (y == 1)).sum()), int(((lab == 0) & (y == 1)).sum())
        tn, fp = int(((lab == 0) & (y == 0)).sum()), int(((lab == 1) & (y == 0)).sum())
        se_lo, se_hi = proportion_confint(tp, tp + fn, method="wilson")
        sp_lo, sp_hi = proportion_confint(tn, tn + fp, method="wilson")
        point = metrics(y, p, t)
        bs = {k: [] for k in point}
        for b in boots:
            if y[b].sum() == 0:
                continue
            try:
                for k, v in metrics(y[b], p[b], t).items():
                    bs[k].append(v)
            except Exception:
                continue
        row = {"model": nm, "threshold": t, "AUC": auc, "AUC low": auc - z * np.sqrt(var), "AUC high": auc + z * np.sqrt(var),
               "sensitivity": tp / (tp + fn), "sensitivity low": se_lo, "sensitivity high": se_hi,
               "specificity": tn / (tn + fp), "specificity low": sp_lo, "specificity high": sp_hi,
               "accuracy": (tp + tn) / len(y), "share called injured": lab.mean(), "TP": tp, "FN": fn, "TN": tn, "FP": fp}
        for k, v in point.items():
            row[k] = v
            row[f"{k} low"], row[f"{k} high"] = np.percentile(bs[k], [2.5, 97.5])
        rows.append(row)
    res = pd.DataFrame(rows)
    res.round(4).to_csv(TABLES / "8c_test_scores.csv", index=False)
    show = res[["model", "threshold", "AUC", "AUC low", "AUC high", "sensitivity", "specificity", "kappa", "F1", "balanced accuracy", "Brier", "calibration slope", "share called injured"]]
    print(show.round(3).to_string())
