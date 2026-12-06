"""Step 6c3: one scaling rule per column (student, 6 Dec: no single rule for everything).

The method of each column is chosen from its type and shape; mean, SD, median and IQR come from the training set only.
Table 6c_scaling_plan.csv. The saved design files (step6_design_*.csv) follow this plan.
"""
import numpy as np
import pandas as pd
from scipy import stats

from feature_tools import design, references
from step6_tools import DATA, TABLES, make_features

final = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
SEL = list(final.index[final.selected])
raw_tr, raw_te = pd.read_csv(DATA / "step6_train_imputed.csv"), pd.read_csv(DATA / "step6_test_imputed.csv")
tr, te = (make_features(d[d.imp == 1]).reset_index(drop=True) for d in (raw_tr, raw_te))
tr["speed"], te["speed"] = tr.speed_mph, te.speed_mph
refs = references(tr)
x_tr, x_te = design(tr, SEL, refs).astype(float), design(te, SEL, refs).astype(float)

# method per column: none (kept 0/1 or in its natural unit), z, log_z (log(1 + x), then z), robust
METHOD = {c: "none" for c in x_tr.columns if c != "vehicle_age"}
METHOD["vehicle_age"] = "z"
REASON = {"none": "0/1 dummy: the coefficient stays 'yes against no'; the z-score of a rare dummy only inflates its penalty-free size",
          "z": "number with a short tail (value 0 to 9, no zero spike): z-score gives 'per SD' and puts it on the dummies' scale for penalties"}
extra = {"log_speed": ("log_z", "skew 2.4 and a spike at 0: the log first (skew 0.68), then z; robust scaling would keep the skew (median 0, IQR 9)"),
         "hour_sin": ("none", "already between -1 and 1; z-score changes nothing useful"),
         "hour_cos": ("none", "already between -1 and 1; z-score changes nothing useful"),
         "n_sv_contact": ("none", "replaced by the 0/1 flag 'ADS contact 2+' (skew 4.6, almost always 1)"),
         "n_cp_contact": ("none", "replaced by the 0/1 flag 'partner contact 2+'")}


def stats_of(c, v_tr, v_te, m):
    mu, sd, med, iqr = v_tr.mean(), v_tr.std(), v_tr.median(), v_tr.quantile(0.75) - v_tr.quantile(0.25)
    f = {"none": lambda v: v, "z": lambda v: (v - mu) / sd, "robust": lambda v: (v - med) / iqr,
         "log_z": lambda v: (np.log1p(v) - np.log1p(v_tr).mean()) / np.log1p(v_tr).std()}[m]
    a, b = f(v_tr), f(v_te)
    return {"column": c, "method": m, "train mean": mu, "train SD": sd, "median": med, "IQR": iqr, "skewness before": stats.skew(v_tr), "skewness after": stats.skew(a),
            "after: train mean": a.mean(), "after: train SD": a.std(), "after: test mean": b.mean(), "after: test SD": b.std(), "max |value| after (train)": a.abs().max()}


rows = []
for c in x_tr.columns:
    r = stats_of(c, x_tr[c], x_te[c], METHOD[c])
    r["reason"] = REASON[METHOD[c]]
    r["in the selected set"] = True
    rows.append(r)
for c, (m, why) in extra.items():
    v_tr = {"log_speed": tr.speed, "hour_sin": tr.hour_sin, "hour_cos": tr.hour_cos, "n_sv_contact": tr.n_sv_contact, "n_cp_contact": tr.n_cp_contact}[c]
    v_te = {"log_speed": te.speed, "hour_sin": te.hour_sin, "hour_cos": te.hour_cos, "n_sv_contact": te.n_sv_contact, "n_cp_contact": te.n_cp_contact}[c]
    r = stats_of(c, v_tr, v_te, m); r["reason"] = why; r["in the selected set"] = False
    rows.append(r)
plan = pd.DataFrame(rows)
plan.round(3).to_csv(TABLES / "6c_scaling_plan.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60)
print(plan[["column", "method", "skewness before", "skewness after", "after: train mean", "after: train SD", "after: test mean", "after: test SD", "in the selected set"]].round(2).to_string(index=False))
