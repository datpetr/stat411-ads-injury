"""Step 6c: scaling. Mean, SD, median and IQR come from the training set only; the test set uses the same numbers.

Tables 6c_*.csv, figure reports/figures/step6_features/6c_speed_scaling.png.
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
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

from feature_tools import design, references
from step6_tools import DATA, FIGS, SEED, TABLES, make_features

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11, "figure.titlesize": 12})
GREY, ORANGE = "#888888", "#ff7f0e"

raw_tr = pd.read_csv(DATA / "step6_train_imputed.csv")
raw_te = pd.read_csv(DATA / "step6_test_imputed.csv")
tr = make_features(raw_tr[raw_tr.imp == 1]).reset_index(drop=True)
te = make_features(raw_te[raw_te.imp == 1]).reset_index(drop=True)
tr["speed"], te["speed"] = tr.speed_mph, te.speed_mph
tr["n_sv"], te["n_sv"] = tr.n_sv_contact, te.n_sv_contact
tr["n_cp"], te["n_cp"] = tr.n_cp_contact, te.n_cp_contact
NUMS = ["speed", "log_speed", "vehicle_age", "hour_sin", "hour_cos", "n_sv", "n_cp"]

# ---------- numbers: z-score with training mean and SD ----------
rows = []
for c in NUMS:
    mu, sd = tr[c].mean(), tr[c].std()
    med, iqr = tr[c].median(), tr[c].quantile(0.75) - tr[c].quantile(0.25)
    ztr, zte = (tr[c] - mu) / sd, (te[c] - mu) / sd
    rows.append({"variable": c, "train mean": mu, "train SD": sd, "median": med, "IQR": iqr, "skewness": stats.skew(tr[c]),
                 "z train mean": ztr.mean(), "z train SD": ztr.std(), "z test mean": zte.mean(), "z test SD": zte.std(),
                 "max |z| train": ztr.abs().max(), "max |z| test": zte.abs().max(),
                 "robust: share beyond 3 IQR": ((((tr[c] - med) / iqr).abs() > 3).mean() if iqr > 0 else np.nan)})
summ = pd.DataFrame(rows)
summ.round(3).to_csv(TABLES / "6c_scaling_summary.csv", index=False)

# ---------- speed: four scalings compared ----------
sp = tr.speed
variants = {"raw (mph)": sp, "z-score of speed": (sp - sp.mean()) / sp.std(),
            "log(1 + speed), then z": (tr.log_speed - tr.log_speed.mean()) / tr.log_speed.std(),
            "robust (median, IQR)": (sp - sp.median()) / (sp.quantile(0.75) - sp.quantile(0.25))}
cmp_rows = [{"scaling": k, "skewness": stats.skew(v), "max |value|": v.abs().max(), "share above 3": (v.abs() > 3).mean()} for k, v in variants.items()]
pd.DataFrame(cmp_rows).round(3).to_csv(TABLES / "6c_speed_scalings.csv", index=False)
fig, axes = plt.subplots(2, 4, figsize=(11, 4.8), gridspec_kw={"height_ratios": [3, 1.3]})
for j, (k, v) in enumerate(variants.items()):
    axes[0][j].hist(v, bins=30, color=GREY); axes[0][j].set_title(k, fontsize=10)
    axes[1][j].boxplot(v, vert=False, patch_artist=True, boxprops=dict(facecolor="#dddddd"), medianprops=dict(color="k"), widths=0.6)
    axes[1][j].set_yticks([]); axes[1][j].set_xlabel("value")
    axes[0][j].set_xticklabels([]) if False else None
axes[0][0].set_ylabel("records")
fig.suptitle("Speed on four scales (training set): the z-score keeps the skew; log first reduces it")
fig.tight_layout(); fig.savefig(FIGS / "6c_speed_scaling.png", dpi=150); plt.close(fig)

# ---------- does scaling change a model? ----------
FEATS = ["partner_group", "road_group", "company_group", "weather_group", "movement_group", "ads_2plus", "cp_2plus", "night", "operator_present", "vehicle_age"]
refs = references(tr)
x_tr, y = design(tr, FEATS, refs), tr.y
dummy_cols = [c for c in x_tr.columns if c != "vehicle_age"]
# 1. unscaled logistic regression = scaled: same fit
ll_raw = sm.Logit(y, sm.add_constant(x_tr)).fit(disp=0, maxiter=200).llf
x_z = x_tr.copy(); x_z["vehicle_age"] = (x_z["vehicle_age"] - tr.vehicle_age.mean()) / tr.vehicle_age.std()
ll_z = sm.Logit(y, sm.add_constant(x_z)).fit(disp=0, maxiter=200).llf
# 2. penalised models: AUC with 5-fold CV, scaler fitted inside each fold
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
cols_age = ["vehicle_age"]
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import FunctionTransformer
out = [{"model": "logistic regression, no penalty", "scaling": "none", "log-likelihood": ll_raw},
       {"model": "logistic regression, no penalty", "scaling": "z of vehicle age", "log-likelihood": ll_z}]
for pen, solver in [("l2", "lbfgs"), ("l1", "liblinear")]:
    for C in [0.05, 1.0]:
        for name, tf in [("none", FunctionTransformer()), ("z of vehicle age only (dummies 0/1)", ColumnTransformer([("z", StandardScaler(), cols_age)], remainder="passthrough")),
                         ("z of all columns (dummies too)", StandardScaler()), ("robust of all columns", RobustScaler())]:
            pipe = make_pipeline(tf, LogisticRegression(penalty=pen, C=C, solver=solver, max_iter=2000))
            auc = cross_val_score(pipe, x_tr, y, cv=cv, scoring="roc_auc")
            out.append({"model": f"{'Ridge' if pen == 'l2' else 'Lasso'} (C = {C})", "scaling": name, "CV AUC": auc.mean(), "SD": auc.std()})
eff = pd.DataFrame(out)
eff.round(4).to_csv(TABLES / "6c_scaling_effect.csv", index=False)

# ---------- scaled design saved for the next steps (training mean and SD only) ----------
mu, sd = tr.vehicle_age.mean(), tr.vehicle_age.std()
x_te = design(te, FEATS, refs)
for d_, nm in [(x_tr, "train"), (x_te, "test")]:
    z = d_.copy(); z["vehicle_age"] = (z["vehicle_age"] - mu) / sd
    z.insert(0, "y", (tr if nm == "train" else te).y.values)
    z.to_csv(DATA / f"step6_design_{nm}.csv", index=False)
pd.DataFrame([{"vehicle_age mean (train)": mu, "vehicle_age SD (train)": sd}]).round(4).to_csv(TABLES / "6c_scaler.csv", index=False)

pd.set_option("display.width", 220, "display.max_columns", 30)
print(summ.round(3).to_string(index=False)); print(pd.DataFrame(cmp_rows).round(3).to_string(index=False)); print(eff.round(4).to_string(index=False))
