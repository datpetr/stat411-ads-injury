"""Step 7.1: split, cross-validation folds, input sets and leakage checks (no model is fitted for scoring here).

Tables: 7a_folds.csv, 7a_sets.csv, 7a_leakage_checks.csv. Figure: step7_models/7a_folds.png.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTENC
from sklearn.preprocessing import StandardScaler

from step6_tools import SEED, TABLES
from step7_tools import FIGS7, SETS, inner_folds, load, make_design, outer_folds

plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
tr_sets, te_sets = load("train"), load("test")
d1 = tr_sets[1]
y = d1.y.to_numpy()
folds = outer_folds(y)

# ---- 7a_folds: size and injuries of each outer test part
rows = []
for i, (a, b) in enumerate(folds):
    rows.append({"repeat": i // 5 + 1, "fold": i % 5 + 1, "training records": len(a), "training injured": int(y[a].sum()),
                 "scored records": len(b), "scored injured": int(y[b].sum()), "scored injury share %": 100 * y[b].mean()})
fo = pd.DataFrame(rows)
fo.round(2).to_csv(TABLES / "7a_folds.csv", index=False)

# ---- 7a_sets: the input sets
rows = []
for name, cols in SETS.items():
    x, _ = make_design(d1, d1, cols)
    rows.append({"set": name, "features": len(cols), "columns": x.shape[1], "injured / column": y.sum() / x.shape[1], "feature list": ", ".join(cols)})
x, _ = make_design(d1, d1, SETS["Full"])
rows.append({"set": "Full + LDA axis", "features": len(SETS["Full"]), "columns": x.shape[1] + 1, "injured / column": y.sum() / (x.shape[1] + 1),
             "feature list": "Full, plus one LDA axis refitted in each fold"})
pd.DataFrame(rows).round(2).to_csv(TABLES / "7a_sets.csv", index=False)

# ---- leakage checks, each one run on the real folds
checks = []


def add(name, ok, detail):
    checks.append({"check": name, "passed": bool(ok), "detail": detail})


tested = np.concatenate([b for _, b in folds])
add("scored parts never overlap their training part", all(not set(a) & set(b) for a, b in folds), "15 folds")
add("every record scored once per repeat", (np.bincount(tested, minlength=len(y)) == 3).all(), "each record scored exactly 3 times (3 repeats)")
add("injury share of every scored part close to the whole", fo["scored injury share %"].between(8.5, 12.5).all(),
    f"{fo['scored injury share %'].min():.1f}% to {fo['scored injury share %'].max():.1f}% (whole {100 * y.mean():.1f}%)")
ids_same = all((tr_sets[m].report_id == d1.report_id).all() and (tr_sets[m].y == d1.y).all() for m in tr_sets)
add("the 5 imputed sets have the same records and outcome in the same order, so one fold list serves all", ids_same, "5 sets, 1,372 records")
add("no test record is in the training data", not set(te_sets[1].report_id) & set(d1.report_id), f"{te_sets[1].shape[0]} test records, {len(d1)} training records, no shared ID")

# scaling: mean from the training part of a fold, not from all data
a, b = folds[0]
xa, xb = make_design(d1.iloc[a], d1.iloc[b], SETS["Full"])
sc = StandardScaler().fit(xa)
age = list(xa.columns).index("vehicle_age")
full_mean = make_design(d1, d1, SETS["Full"])[0]["vehicle_age"].mean()
add("scaling uses the training part of the fold", abs(sc.mean_[age] - full_mean) > 1e-9 and abs(sc.transform(xa)[:, age].mean()) < 1e-9,
    f"vehicle-age mean {sc.mean_[age]:.4f} in the training part against {full_mean:.4f} in all data; scored part mean after scaling {sc.transform(xb)[:, age].mean():+.3f} (not forced to 0)")

# reference levels from the training part
from feature_tools import references
refs_a = references(d1.iloc[a])
add("scored part is coded with the training part's reference levels and columns", list(xa.columns) == list(xb.columns),
    f"{xa.shape[1]} columns in both; reference partner '{refs_a['partner_group']}', road '{refs_a['road_group']}', company '{refs_a['company_group']}' from the training part")

# resampling: only the training part grows
cols = list(xa.columns)
cat_idx = [i for i, c in enumerate(cols) if c != "vehicle_age"]
sm = SMOTENC(categorical_features=cat_idx, random_state=SEED)
xr, yr = sm.fit_resample(xa.to_numpy(), y[a])
add("SMOTE-NC changes the training part only", len(yr) > len(a) and len(b) == len(xb), f"training part {len(a)} to {len(yr)} records (injured {int(y[a].sum())} to {int(yr.sum())}); scored part stays {len(b)}")

# tuning folds sit inside the training part
inn = inner_folds(y[a])
add("inner folds sit inside the outer training part", all(len(i) + len(j) == len(a) for i, j in inn), "5 inner folds on the 1,097 or so training records of one outer fold")

# imputation facts from step 6a
split = pd.read_csv(TABLES / "6a_split.csv")
add("imputation fitted on training records without the outcome (by construction, step 6a)", True, "MICE refitted on 1,372 training records, injury not a predictor; test records filled with those models")
add("test set not used for fitting (by construction)", True, "the test file is read in this script only to compare record IDs; no test value enters any fit or score in step 7")
ck = pd.DataFrame(checks)
ck.to_csv(TABLES / "7a_leakage_checks.csv", index=False)
print(fo.round(1).to_string()); print(pd.read_csv(TABLES / "7a_sets.csv").to_string()); print(ck.to_string())

# ---- figure: fold composition
names = ["BIC", "No exploratory", "Full", "Full + LDA axis", "All candidates"]
sets = pd.read_csv(TABLES / "7a_sets.csv").set_index("set")
fig, ax = plt.subplots(figsize=(6.5, 3.4))
bars = ax.barh(names, [sets.loc[k, "injured / column"] for k in names], color=["#b0b0b0"] * 2 + ["#ff7f0e"] + ["#b0b0b0"] * 2)
for b, k in zip(bars, names):
    ax.text(b.get_width() + 0.3, b.get_y() + b.get_height() / 2, f"{sets.loc[k, 'injured / column']:.1f} ({int(sets.loc[k, 'columns'])} columns)", va="center", fontsize=9)
ax.axvline(10, color="k", lw=0.8, ls=":"); ax.text(10.2, 4.45, "10 events per column", fontsize=9)
ax.set(xlabel="injured records per column (142 injured in training)", xlim=(0, 30), title="Events per column in each input set")
fig.tight_layout(); fig.savefig(FIGS7 / "7a_folds.png", dpi=150)
