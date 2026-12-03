"""Step G: final fits on the whole training set, one scoring of the test set, comparisons, interpretation,
and an external check on the archive file. Settings and thresholds are saved before the test set is scored."""
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_curve
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

from eda_tools import wilson
from feature_tools import build_features, design, references
from model_tools import ALL, firth_fit, fit_tuned, metrics, model, prepare

warnings.filterwarnings("ignore", category=ConvergenceWarning)  # unpenalized fit on the separated all-features set
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
SEED, BOOT = 411, 2000
BEST = ("logistic (selected)", "none")  # best linear model (plan decision 0.1)

d = prepare(pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv"))
tr, te = d[d["split"] == "train"].reset_index(drop=True), d[d["split"] == "test"].reset_index(drop=True)
ytr, yte = tr["y"].to_numpy(), te["y"].to_numpy()
CONFIGS = ([(inp, "none") for inp in ["selected", "all", "PCA"]] +
           [("all", pen) for pen in ["Ridge", "Lasso", "Elastic Net"]])
BALANCE = ["none", "SMOTE-NC", "ROSE", "cost-sensitive"]
name = lambda inp, pen: f"{pen} (all)" if pen != "none" else f"logistic ({inp})"

# 1. Final fits and thresholds on the training set only; saved before any test record is scored
fitted, settings = {}, []
for inp, pen in CONFIGS:
    for bal in BALANCE:
        pipe, grid = model(inp, pen, bal, seed=SEED)
        best, params, thr = fit_tuned(pipe, grid, tr, ytr, seed=SEED)
        key = (name(inp, pen), bal)
        fitted[key] = (best, thr)
        row = {"model": key[0], "balance": bal, "threshold": thr, **{k.split("__")[1]: v for k, v in params.items()}}
        if inp == "PCA":
            row["pca_components"] = best.named_steps["pca"].k_
        settings.append(row)
pd.DataFrame(settings).to_csv(TABLES / "21_final_settings.csv", index=False)
print(pd.DataFrame(settings).round(4).to_string())


# 2. The test set, scored once
def delong_parts(y, s):
    """DeLong structural components of the AUC."""
    pos, neg = s[y == 1], s[y == 0]
    psi = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    return psi.mean(axis=1), psi.mean(axis=0)


def delong_ci(y, s):
    v10, v01 = delong_parts(y, s)
    auc, se = v10.mean(), np.sqrt(v10.var(ddof=1) / len(v10) + v01.var(ddof=1) / len(v01))
    return auc, auc - 1.96 * se, auc + 1.96 * se


def delong_test(y, s1, s2):
    """DeLong test for two correlated ROC curves on the same records."""
    a10, a01 = delong_parts(y, s1)
    b10, b01 = delong_parts(y, s2)
    var = (np.var(a10 - b10, ddof=1) / len(a10)) + (np.var(a01 - b01, ddof=1) / len(a01))
    z = (a10.mean() - b10.mean()) / np.sqrt(var)
    return a10.mean() - b10.mean(), z, 2 * stats.norm.sf(abs(z))


def scores_with_ci(y, p, thr, rng):
    """Point estimates, DeLong interval for AUC, Wilson for sensitivity and specificity, bootstrap for the rest."""
    m = metrics(y, p, thr)
    _, m["auc_low"], m["auc_high"] = delong_ci(y, p)
    yhat = p >= thr
    m["sensitivity_low"], m["sensitivity_high"] = wilson((yhat & (y == 1)).sum(), (y == 1).sum())
    m["specificity_low"], m["specificity_high"] = wilson((~yhat & (y == 0)).sum(), (y == 0).sum())
    boot = []
    for _ in range(BOOT):
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(i):
            b = metrics(y[i], p[i], thr)
            boot.append([b[k] for k in BOOT_KEYS])
    lo, hi = np.percentile(np.array(boot), [2.5, 97.5], axis=0)
    for k, a, b_ in zip(BOOT_KEYS, lo, hi):
        m[f"{k}_low"], m[f"{k}_high"] = a, b_
    return m


BOOT_KEYS = ["kappa", "f1", "balanced_accuracy", "avg_precision", "brier", "calib_intercept", "calib_slope"]
rng = np.random.default_rng(SEED)
pred, rows = {}, []
for key, (best, thr) in fitted.items():
    p = best.predict_proba(te)[:, 1]
    pred[key] = p
    rows.append({"model": key[0], "balance": key[1], **scores_with_ci(yte, p, thr, rng)})
test = pd.DataFrame(rows)
test.to_csv(TABLES / "21_test_metrics.csv", index=False)
print(test[["model", "balance", "auc", "auc_low", "auc_high", "sensitivity", "specificity", "kappa", "f1",
            "brier", "calib_slope"]].round(3).to_string())

# 3. Comparisons on the test set: DeLong against the best linear model; McNemar balanced against imbalanced
comp = []
for key in fitted:
    if key != BEST:
        diff, z, p = delong_test(yte, pred[key], pred[BEST])
        comp.append({"test": "DeLong AUC", "model": " | ".join(key), "against": " | ".join(BEST),
                     "difference": diff, "statistic": z, "p": p})
mc = []
for key in fitted:
    if key[1] != "none":
        base = (key[0], "none")
        a = pred[key] >= fitted[key][1]
        b = pred[base] >= fitted[base][1]
        right_a, right_b = a == yte.astype(bool), b == yte.astype(bool)
        table = [[(right_a & right_b).sum(), (right_a & ~right_b).sum()],
                 [(~right_a & right_b).sum(), (~right_a & ~right_b).sum()]]
        disc = table[0][1] + table[1][0]
        r = mcnemar(table, exact=disc < 25)
        mc.append({"test": "McNemar" + (" (exact)" if disc < 25 else ""), "model": " | ".join(key),
                   "against": " | ".join(base), "difference": (right_a.mean() - right_b.mean()),
                   "statistic": r.statistic, "p": r.pvalue, "discordant": disc})
comp, mc = pd.DataFrame(comp), pd.DataFrame(mc)
comp["p_holm"] = multipletests(comp["p"], method="holm")[1]
mc["p_holm"] = multipletests(mc["p"], method="holm")[1]
comps = pd.concat([comp, mc])
comps.to_csv(TABLES / "21_test_comparisons.csv", index=False)
print(comps.round(4).to_string())

# 4. Cross-validation against test
cv = pd.read_csv(TABLES / "20_summary.csv")
both = cv.merge(test, on=["model", "balance"])
cmp = both[["model", "balance", "auc_mean", "auc_std", "auc", "sensitivity_mean", "sensitivity", "specificity_mean",
            "specificity", "kappa_mean", "kappa"]].rename(columns={"auc": "auc_test", "sensitivity": "sens_test",
                                                                   "specificity": "spec_test", "kappa": "kappa_test"})
cmp["auc_test_within_cv_2sd"] = (cmp["auc_test"] - cmp["auc_mean"]).abs() <= 2 * cmp["auc_std"]
cmp.to_csv(TABLES / "21_cv_vs_test.csv", index=False)
print(cmp.round(3).to_string())

# 5. Firth check for the all-features logistic regression (separation in training)
refs = references(tr)
xa_tr, xa_te = design(tr, ALL, refs), design(te, ALL, refs).reindex(columns=design(tr, ALL, refs).columns,
                                                                    fill_value=0.0)
fb, _ = firth_fit(xa_tr, ytr)
p_firth = 1 / (1 + np.exp(-(fb["const"] + xa_te.to_numpy() @ fb.drop("const").to_numpy())))
firth_auc = delong_ci(yte, p_firth)
pd.DataFrame([{"model": "logistic (all), Firth", "auc": firth_auc[0], "auc_low": firth_auc[1],
               "auc_high": firth_auc[2],
               "auc_plain": test.set_index(["model", "balance"]).loc[("logistic (all)", "none"), "auc"]}]).to_csv(
    TABLES / "21_firth_test.csv", index=False)
print("Firth all-features test AUC:", np.round(firth_auc, 3))

# 6. Interpretation: odds ratios of the best linear model next to Lasso and Elastic Net (per SD)
ors = pd.read_csv(TABLES / "18_odds_ratios.csv")
ors = ors[ors["set"] == "selected"].set_index("term")
pen = pd.read_csv(TABLES / "19_coefficients.csv")
pen = pen[pen["penalty"] == "best"].pivot(index="column", columns="model", values="coef")
interp = ors[["odds_ratio", "or_low", "or_high", "p"]].join(np.exp(pen[["Lasso", "Elastic Net", "Ridge"]]).add_prefix(
    "or_per_sd_"), how="outer")
interp.to_csv(TABLES / "21_interpretation.csv")
print(interp.round(3).to_string())

# 7. External check on the archive file (different reporting rules, 2021 to 2025)
arc = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_archive.csv", keep_default_na=False, na_values=[""])
n0 = len(arc)
arc = arc.dropna(subset=["injury", "roadway_type", "sv_movement", "model_year", "hour"])
arc = prepare(build_features(arc))
arc["y"] = (arc["injury"] == "yes").astype(int)
ya = arc["y"].to_numpy()
arows = []
for key in [(name(inp, pen), "none") for inp, pen in CONFIGS] + [(BEST[0], b) for b in BALANCE[1:]]:
    best, thr = fitted[key]
    p = best.predict_proba(arc)[:, 1]
    m = metrics(ya, p, thr)
    _, m["auc_low"], m["auc_high"] = delong_ci(ya, p)
    arows.append({"model": key[0], "balance": key[1], **m})
archive = pd.DataFrame(arows)
archive.insert(2, "records", len(arc))
archive.insert(3, "injuries", int(ya.sum()))
archive.to_csv(TABLES / "21_archive.csv", index=False)
print(f"archive: {len(arc)} of {n0} records used ({ya.sum()} injuries)")
print(archive[["model", "balance", "auc", "auc_low", "auc_high", "sensitivity", "specificity", "kappa",
               "calib_intercept", "calib_slope"]].round(3).to_string())

# Figures: ROC curves of the imbalanced models; calibration of the best linear model by version
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(7, 3.0))
for (inp, pen) in CONFIGS:
    key = (name(inp, pen), "none")
    fpr, tpr, _ = roc_curve(yte, pred[key])
    auc = test.set_index(["model", "balance"]).loc[key, "auc"]
    ax[0].plot(fpr, tpr, lw=1.4 if key == BEST else 0.8, label=f"{key[0]} ({auc:.2f})")
ax[0].plot([0, 1], [0, 1], color="grey", lw=0.5, ls="--")
ax[0].set(xlabel="1 - specificity", ylabel="sensitivity", title="Test set, imbalanced models")
ax[0].legend(frameon=False, fontsize=6, loc="lower right")
COL = {"none": "#4c72b0", "SMOTE-NC": "#dd8452", "ROSE": "#55a868", "cost-sensitive": "#c44e52"}
for bal in BALANCE:
    p = pred[(BEST[0], bal)]
    q = pd.qcut(p, 5, duplicates="drop")
    g = pd.DataFrame({"p": p, "y": yte}).groupby(q, observed=True).mean()
    ax[1].plot(g["p"], g["y"], "o-", ms=3, color=COL[bal], label=bal)
ax[1].plot([0, 1], [0, 1], color="grey", lw=0.5, ls="--")
ax[1].set(xlabel="mean predicted risk (5 groups)", ylabel="observed injury share",
          title="Calibration, logistic (selected)", xlim=(0, 1), ylim=(0, 1))
ax[1].legend(frameon=False, fontsize=6)
fig.tight_layout()
fig.savefig(FIG / "21_roc_calibration.pdf")
fig.savefig(FIG / "21_roc_calibration.png", dpi=200)
