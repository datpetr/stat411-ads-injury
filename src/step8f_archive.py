"""Step 8.6: extra check on the archive file (2021-2025, crashes not in the current file). Fixed models of 8.2, no refitting, no tuning.

Same features as step 6 (make_features). Records with a missing value in any column the models use are left out (no imputation here).
Probability = mean over the 5 fits; label threshold = pooled training Youden threshold. Table 8f_archive_scores.csv.
The reporting rules differ from the current file, so lower scores would not mean the model is wrong.
"""
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

from step6_tools import DATA, SEED, TABLES, make_features
from step8c_test import delong_var, metrics

warnings.filterwarnings("ignore")
USED = ["crash_with", "roadway_type", "reporting_entity", "n_sv_contact", "n_cp_contact", "hour", "model_year", "inc_year", "weather", "sv_movement", "operator_present"]

if __name__ == "__main__":
    store = joblib.load(DATA / "step8_models.joblib")
    models, thr = store["models"], store["pooled threshold"]
    a = pd.read_csv(DATA / "sgo_ads_clean_archive.csv", keep_default_na=False, na_values=[""])
    known = a[a.injury.notna()]
    cc = known.dropna(subset=USED).copy()
    cc["y"] = (cc.injury == "yes").astype(int)
    f = make_features(cc).reset_index(drop=True)
    y = f.y.to_numpy()
    print(f"archive records {len(a)}, known injury {len(known)}, complete {len(f)}, injured {y.sum()} ({y.mean():.1%})")
    rng = np.random.default_rng(SEED)
    boots = [rng.integers(0, len(y), len(y)) for _ in range(2000)]
    z = stats.norm.ppf(0.975)
    rows = []
    for nm, t in thr.items():
        p = np.mean([models[(nm, m)].predict(f) for m in range(1, 6)], axis=0)
        lab = (p >= t).astype(int)
        auc, var = delong_var(y, p)
        tp, fn = int(((lab == 1) & (y == 1)).sum()), int(((lab == 0) & (y == 1)).sum())
        tn, fp = int(((lab == 0) & (y == 0)).sum()), int(((lab == 1) & (y == 0)).sum())
        se_lo, se_hi = proportion_confint(tp, tp + fn, method="wilson")
        sp_lo, sp_hi = proportion_confint(tn, tn + fp, method="wilson")
        point = metrics(y, p, t)
        bs = {k: [] for k in point}
        for b in boots:
            for k, v in metrics(y[b], p[b], t).items():
                bs[k].append(v)
        row = {"model": nm, "records": len(y), "injured": int(y.sum()), "threshold": t, "AUC": auc, "AUC low": auc - z * np.sqrt(var), "AUC high": auc + z * np.sqrt(var),
               "sensitivity": tp / (tp + fn), "sensitivity low": se_lo, "sensitivity high": se_hi, "specificity": tn / (tn + fp), "specificity low": sp_lo, "specificity high": sp_hi,
               "share called injured": lab.mean()}
        for k, v in point.items():
            row[k] = v
            row[f"{k} low"], row[f"{k} high"] = np.percentile(bs[k], [2.5, 97.5])
        rows.append(row)
    res = pd.DataFrame(rows)
    res.round(4).to_csv(TABLES / "8f_archive_scores.csv", index=False)
    print(res[["model", "AUC", "AUC low", "AUC high", "sensitivity", "specificity", "kappa", "F1", "Brier", "calibration slope", "share called injured"]].round(3).to_string())
