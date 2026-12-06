"""Step 8.2: final fits on the whole training part (5 imputed sets). The test set is not read here.

For each configuration and imputed set: tune on the whole training part (5 inner folds), fit, and keep the 5-fold out-of-fold training probabilities.
The threshold is Youden's J on the out-of-fold probabilities averaged over the 5 sets. Settings are saved before any test record is scored.
Outputs: tables/8b_settings.csv, tables/8b_oof_summary.csv, data/processed/step8_models.joblib.
"""
import warnings

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import roc_auc_score

from step6_tools import DATA, TABLES
from step7_tools import load
from step8_tools import Final, youden

warnings.filterwarnings("ignore")
CONFIGS = [("Full", None, "Logistic", "Imbalanced"), ("All candidates", None, "Logistic", "Imbalanced"), ("Full", "PCA", "Logistic", "Imbalanced"),
           ("Full", "FAMD", "Logistic", "Imbalanced"), ("Full", "PCA", "Ridge", "Imbalanced"), ("Full", "FAMD", "Ridge", "Imbalanced")]
CONFIGS += [(inp, None, m, "Imbalanced") for inp in ["Full", "All candidates"] for m in ["Ridge", "Lasso", "Elastic Net"]]
CONFIGS += [("Full", None, "Ridge", v) for v in ["Class weights", "SMOTE-NC", "ROSE"]]


def name(cfg):
    inp, red, model, version = cfg
    return f"{model}, {red or inp}" + ("" if version == "Imbalanced" else f", {version}")


def one(cfg, imp, d):
    return cfg, imp, Final(cfg[0], cfg[1], cfg[2], cfg[3]).fit(d, d.y.to_numpy())


if __name__ == "__main__":
    sets5 = load("train")
    y = sets5[1].y.to_numpy()
    out = Parallel(n_jobs=-1)(delayed(one)(c, m, d) for c in CONFIGS for m, d in sets5.items())
    models = {(name(c), m): f for c, m, f in out}
    rows, summ = [], []
    for c in CONFIGS:
        fits = [models[(name(c), m)] for m in sets5]
        oof = np.mean([f.oof for f in fits], axis=0)
        thr = youden(y, oof)
        for m, f in zip(sets5, fits):
            rows.append({"model": name(c), "input": c[0], "reduction": c[1] or "none", "version": c[3], "imputed set": m, "C": f.c, "l1 ratio": f.l1,
                         "sampling ratio": f.ratio, "components": getattr(f, "k", np.nan), "threshold (this set)": f.threshold, "threshold (pooled)": thr})
        summ.append({"model": name(c), "pooled threshold": thr, "out-of-fold AUC (averaged over sets)": roc_auc_score(y, oof),
                     "share of training records called injured": float((oof >= thr).mean())})
    pd.DataFrame(rows).round(5).to_csv(TABLES / "8b_settings.csv", index=False)
    pd.DataFrame(summ).round(4).to_csv(TABLES / "8b_oof_summary.csv", index=False)
    joblib.dump({"models": models, "pooled threshold": {r["model"]: r["pooled threshold"] for r in summ}}, DATA / "step8_models.joblib")
    print(pd.DataFrame(summ).round(3).to_string())
    print(pd.DataFrame(rows).groupby("model")[["C", "l1 ratio", "sampling ratio", "components"]].median().round(3).to_string())
