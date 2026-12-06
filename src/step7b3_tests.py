"""Step 7.3b: tests of the logistic model: each coefficient (Wald and likelihood ratio), the whole model, goodness of fit.

Full set, Firth fits (separation fix of 7.3). Coefficient tests are pooled over the 5 imputed sets (Rubin's rules);
the whole-model, deviance and Pearson tests use imputed set 1. Tables 7b_coef_tests.csv, 7b_model_tests.csv, 7b_gof.csv.
"""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from step6_tools import SEED, TABLES
from step7_tools import SETS, firth, load, make_design

warnings.filterwarnings("ignore")
sets5 = load("train")
d1 = sets5[1]
y = d1.y.to_numpy()
n = len(y)
x1, _ = make_design(d1, d1, SETS["Full"])
k = x1.shape[1]

# ---------- each coefficient: Wald (pooled) and likelihood-ratio (drop that column) ----------
est, var, lr = [], [], []
for m, d in sets5.items():
    x, _ = make_design(d, d, SETS["Full"])
    ym = d.y.to_numpy()
    b, cov, ll, _ = firth(x, ym)
    est.append(pd.Series(b[1:], index=x.columns)); var.append(pd.Series(np.diag(cov)[1:], index=x.columns))
    lr.append(pd.Series({c: 2 * (ll - firth(x.drop(columns=c), ym)[2]) for c in x.columns}))
est, var, lr = pd.concat(est, axis=1), pd.concat(var, axis=1), pd.concat(lr, axis=1)
q, w, bv = est.mean(1), var.mean(1), est.var(1, ddof=1)
tot = w + 1.2 * bv
df = 4 * (1 + w / (1.2 * bv)) ** 2
se = np.sqrt(tot)
ct = pd.DataFrame({"coefficient (log-odds)": q, "SE": se, "t = coef / SE": q / se, "df": df, "Wald p": 2 * stats.t.sf(abs(q / se), df),
                   "LR chi-square (drop column), mean of 5 sets": lr.mean(1), "LR p (median of 5 sets)": pd.Series(np.median(stats.chi2.sf(lr.to_numpy(), 1), axis=1), index=lr.index),
                   "odds ratio": np.exp(q)})
ct.round(4).to_csv(TABLES / "7b_coef_tests.csv")

# ---------- whole model against the intercept-only model, information criteria, pseudo R-squared ----------
b, cov, ll, p = firth(x1, y)
ll0 = firth(np.zeros((n, 0)), y)[2]
lr_all = 2 * (ll - ll0)
plain = sm.Logit(y, sm.add_constant(x1)).fit(disp=0, maxiter=200)
null = sm.Logit(y, np.ones((n, 1))).fit(disp=0)
mcf = 1 - plain.llf / null.llf
cox = 1 - np.exp(2 * (null.llf - plain.llf) / n)
nag = cox / (1 - np.exp(2 * null.llf / n))
# joint Wald test that all slopes are 0 (Firth covariance)
wald = float(b[1:] @ np.linalg.inv(cov[1:, 1:]) @ b[1:])
mt = pd.DataFrame([
    {"test or measure": "likelihood-ratio test against the intercept-only model (Firth)", "value": lr_all, "df": k, "p": stats.chi2.sf(lr_all, k)},
    {"test or measure": "joint Wald test that all slopes are 0 (Firth)", "value": wald, "df": k, "p": stats.chi2.sf(wald, k)},
    {"test or measure": "McFadden R-squared (ordinary fit, set 1)", "value": mcf, "df": np.nan, "p": np.nan},
    {"test or measure": "Nagelkerke R-squared (ordinary fit, set 1)", "value": nag, "df": np.nan, "p": np.nan},
    {"test or measure": "AIC (ordinary fit, set 1)", "value": plain.aic, "df": np.nan, "p": np.nan},
    {"test or measure": "BIC (ordinary fit, set 1)", "value": plain.bic, "df": np.nan, "p": np.nan}])
mt.round(4).to_csv(TABLES / "7b_model_tests.csv", index=False)


# ---------- goodness of fit by covariate pattern: deviance and Pearson, with a parametric bootstrap p-value ----------
def gof(yv, pat, pv):
    """Deviance and Pearson chi-square over the covariate patterns."""
    g = pd.DataFrame({"y": yv, "p": pv, "pat": pat}).groupby("pat").agg(yj=("y", "sum"), nj=("y", "size"), pj=("p", "mean"))
    e = g.nj * g.pj
    dev = 2 * (np.where(g.yj > 0, g.yj * np.log(np.maximum(g.yj, 1e-12) / e), 0) + np.where(g.nj - g.yj > 0, (g.nj - g.yj) * np.log(np.maximum(g.nj - g.yj, 1e-12) / (g.nj - e)), 0)).sum()
    pea = (((g.yj - e) ** 2) / (e * (1 - g.pj))).sum()
    return dev, pea, len(g)


pat = x1.round(6).astype(str).agg("|".join, axis=1).to_numpy()
dev, pea, J = gof(y, pat, p)
rng = np.random.default_rng(SEED)
sim_dev, sim_pea = [], []
for _ in range(1000):
    ys = rng.binomial(1, p)
    ps = firth(x1, ys)[3]
    a_, b_, _ = gof(ys, pat, ps)
    sim_dev.append(a_); sim_pea.append(b_)
dfp = J - (k + 1)
g = pd.DataFrame([
    {"test": "deviance by covariate pattern", "statistic": dev, "df": dfp, "chi-square p (unreliable: small cells)": stats.chi2.sf(dev, dfp), "bootstrap p (1,000 simulations)": (np.sum(np.array(sim_dev) >= dev) + 1) / 1001, "patterns": J},
    {"test": "Pearson chi-square by covariate pattern", "statistic": pea, "df": dfp, "chi-square p (unreliable: small cells)": stats.chi2.sf(pea, dfp), "bootstrap p (1,000 simulations)": (np.sum(np.array(sim_pea) >= pea) + 1) / 1001, "patterns": J}])
fit7 = pd.read_csv(TABLES / "7b_fit.csv")
g.round(4).to_csv(TABLES / "7b_gof.csv", index=False)
print(ct.round(3).to_string()); print(mt.round(3).to_string()); print(g.round(3).to_string()); print(fit7.round(3).to_string())
