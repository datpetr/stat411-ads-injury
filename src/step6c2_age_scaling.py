"""Step 6c2: vehicle age (the only numeric feature selected) on three scales: z, robust (median / IQR), log(1 + age) then z.

Training set, imputed set 1, the 7 selected features. Scalers are fitted inside each CV fold. Table 6c_age_scaling.csv.
"""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, RobustScaler, StandardScaler

from feature_tools import design, references
from step6_tools import DATA, SEED, TABLES

warnings.filterwarnings("ignore")
final = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
SEL = list(final.index[final.selected])
tr = pd.read_csv(DATA / "step6_features_train.csv"); tr = tr[tr.imp == 1].reset_index(drop=True)
x, y = design(tr, SEL, references(tr)).astype(float), tr.y
age = tr.vehicle_age
iqr = age.quantile(0.75) - age.quantile(0.25)
scales = {"z-score": (age - age.mean()) / age.std(), "robust (median, IQR)": (age - age.median()) / iqr,
          "log(1 + age), then z": (np.log1p(age) - np.log1p(age).mean()) / np.log1p(age).std()}
tfs = {"z-score": StandardScaler(), "robust (median, IQR)": RobustScaler(),
       "log(1 + age), then z": make_pipeline(FunctionTransformer(np.log1p), StandardScaler())}
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)
rows = []
for name, v in scales.items():
    xv = x.copy(); xv["vehicle_age"] = v
    m = sm.Logit(y, sm.add_constant(xv)).fit(disp=0, maxiter=500)
    # Box-Tidwell on the scale used: does adding v * log(v shifted) change the fit?
    base = age + 1 if name != "log(1 + age), then z" else np.log1p(age) + 1
    xb = xv.copy(); xb["bt"] = base * np.log(base)
    p_bt = sm.Logit(y, sm.add_constant(xb)).fit(disp=0, maxiter=500).pvalues["bt"]
    row = {"scale of vehicle age": name, "skewness": stats.skew(v), "max |value|": v.abs().max(), "share beyond 3": float((v.abs() > 3).mean()),
           "AIC (no penalty)": m.aic, "coefficient p": m.pvalues["vehicle_age"], "Box-Tidwell p": p_bt}
    for lab, C, pen, solver in [("Ridge C=0.05", 0.05, "l2", "lbfgs"), ("Ridge C=1", 1.0, "l2", "lbfgs"), ("Lasso C=0.05", 0.05, "l1", "liblinear"), ("Lasso C=1", 1.0, "l1", "liblinear")]:
        ct = ColumnTransformer([("age", tfs[name], ["vehicle_age"])], remainder="passthrough")
        pipe = make_pipeline(ct, LogisticRegression(penalty=pen, C=C, solver=solver, max_iter=3000))
        row[f"CV AUC {lab}"] = cross_val_score(pipe, x, y, cv=cv, scoring="roc_auc").mean()
    rows.append(row)
out = pd.DataFrame(rows)
out.round(4).to_csv(TABLES / "6c_age_scaling.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 30)
print(out.round(3).T.to_string())
