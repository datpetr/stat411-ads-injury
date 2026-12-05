"""Step F, part 2: Ridge, Lasso and Elastic Net on the whole training set: tuning (best and 1-SE penalty),
coefficients and coefficient paths. The honest scores come from the nested CV in 20_balancing.py."""
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import GridSearchCV, StratifiedKFold

from model_tools import ALL, C_GRID, SEED, Design, model, prepare

warnings.filterwarnings("ignore", category=ConvergenceWarning)  # saga at very weak penalties
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = prepare(d[d["split"] == "train"].reset_index(drop=True))
y = tr["y"].to_numpy()
cols = Design(ALL).fit(tr).columns_
inner = StratifiedKFold(5, shuffle=True, random_state=SEED)

rows, coefs, paths = [], [], {}
for pen in ["Ridge", "Lasso", "Elastic Net"]:
    pipe, grid = model("all", pen, "none")
    gs = GridSearchCV(pipe, grid, scoring="neg_log_loss", cv=inner, n_jobs=-1).fit(tr, y)
    res = pd.DataFrame(gs.cv_results_)
    l1 = gs.best_params_.get("lr__l1_ratio")
    if l1 is not None:  # the 1-SE rule along C, at the chosen l1 ratio
        res = res[res["param_lr__l1_ratio"] == l1]
    res = res.sort_values("param_lr__C")
    mean, se = -res["mean_test_score"].to_numpy(), res["std_test_score"].to_numpy() / np.sqrt(5)
    best = int(np.argmin(mean))
    one_se = int(np.argmax(mean <= mean[best] + se[best]))  # smallest C (strongest penalty) within 1 SE
    c_best, c_1se = res["param_lr__C"].iloc[best], res["param_lr__C"].iloc[one_se]
    rows.append({"model": pen, "C_best": c_best, "C_1se": c_1se, "l1_ratio": l1, "cv_log_loss_best": mean[best],
                 "cv_log_loss_1se": mean[one_se], "best_at_grid_edge": c_best in (C_GRID.min(), C_GRID.max())})
    for label, C in [("best", c_best), ("1-SE", c_1se)]:
        m = clone(pipe).set_params(lr__C=C, **({"lr__l1_ratio": l1} if l1 is not None else {})).fit(tr, y)
        coefs.append(pd.DataFrame({"model": pen, "penalty": label, "column": cols, "coef": m[-1].coef_[0]}))
    path = []
    for C in C_GRID:  # coefficient path: standardized coefficients against log(1 / C) = log(lambda)
        m = clone(pipe).set_params(lr__C=C, **({"lr__l1_ratio": l1} if l1 is not None else {})).fit(tr, y)
        path.append(m[-1].coef_[0])
    paths[pen] = (np.array(path), c_best, c_1se)
tune = pd.DataFrame(rows)
tune.to_csv(TABLES / "19_tuning.csv", index=False)
coefs = pd.concat(coefs)
coefs.to_csv(TABLES / "19_coefficients.csv", index=False)
print(tune.round(4).to_string())
wide = coefs.pivot_table(index="column", columns=["model", "penalty"], values="coef")
print(wide.round(3).to_string())
print("zero coefficients:", coefs.assign(zero=coefs["coef"] == 0).groupby(["model", "penalty"])["zero"].sum().to_dict())

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 3, figsize=(9, 3.0), sharey=True)
show = {"crash_with=vulnerable road user": "VRU", "areas_group=3+": "3+ areas", "night": "night",
        "road_group=Parking": "parking", "company_group=Zoox": "Zoox", "crash_with=heavy vehicle": "heavy vehicle"}
lam = np.log10(1 / C_GRID)
for ax, (pen, (path, cb, c1)) in zip(axes, paths.items()):
    for j, c in enumerate(cols):
        hl = c in show
        ax.plot(lam, path[:, j], lw=1.2 if hl else 0.5, color=None if hl else "#c9c9c9", label=show.get(c))
    ax.axvline(np.log10(1 / cb), color="black", lw=0.6, ls="--")
    ax.axvline(np.log10(1 / c1), color="black", lw=0.6, ls=":")
    ax.axhline(0, color="grey", lw=0.4)
    ax.set(title=pen, xlabel="log10(lambda)")
axes[0].set_ylabel("standardized coefficient")
axes[0].legend(frameon=False, fontsize=6)
fig.tight_layout()
fig.savefig(FIG / "19_paths.pdf")
fig.savefig(FIG / "19_paths.png", dpi=200)
