"""Shared pieces of step 7: data, input sets, folds. Everything that learns from data is fitted on a training part only."""
import numpy as np
import pandas as pd
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold

from feature_tools import design, references
from step6_tools import DATA, SEED, TABLES

FIGS7 = DATA.parents[1] / "reports" / "figures" / "step7_models"
FIGS7.mkdir(parents=True, exist_ok=True)
FULL = ["partner_group", "road_group", "company_group", "ads_2plus", "cp_2plus", "night", "vehicle_age"]
SETS = {
    "Full": FULL,
    "BIC": ["partner_group", "company_group", "cp_2plus"],
    "No exploratory": [f for f in FULL if f not in ("ads_2plus", "night")],
    "All candidates": FULL[:3] + ["weather_group", "movement_group", "operator_present"] + FULL[3:],
}


def load(split="train"):
    """The 5 imputed sets of the training (or test) features, sorted by record so folds match across sets."""
    d = pd.read_csv(DATA / f"step6_features_{split}.csv")
    return {m: g.sort_values("report_id").reset_index(drop=True) for m, g in d.groupby("imp")}


def outer_folds(y, repeats=3):
    """5 folds x 3 repeats, stratified by injury, seed 411; same record order in every imputed set."""
    return list(RepeatedStratifiedKFold(n_splits=5, n_repeats=repeats, random_state=SEED).split(np.zeros(len(y)), y))


def inner_folds(y, seed=SEED):
    """5 inner folds for tuning inside one outer training part."""
    return list(StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(len(y)), y))


def make_design(train, other, cols):
    """0/1 dummies and vehicle age; reference levels come from the training part only."""
    refs = references(train)
    xtr = design(train, cols, refs).astype(float)
    xot = design(other, cols, refs).astype(float).reindex(columns=xtr.columns, fill_value=0.0)
    return xtr, xot


def corrected_t(diff, n_train, n_test):
    """Nadeau-Bengio corrected resampled t-test on per-fold differences: (t, two-sided p)."""
    from scipy import stats
    var = np.var(diff, ddof=1) * (1 / len(diff) + n_test / n_train)
    t = np.mean(diff) / np.sqrt(var)
    return t, 2 * stats.t.sf(abs(t), len(diff) - 1)


def holm(p):
    """Holm-adjusted p-values."""
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o])
    out = np.empty_like(p)
    out[o] = np.minimum(adj, 1)
    return out


def cal_slope(y, p):
    """Calibration slope: coefficient of the logit of the predicted risk in a logistic fit of the outcome (ideal 1)."""
    import statsmodels.api as sm
    z = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    return float(sm.Logit(y, sm.add_constant(z)).fit(disp=0).params[1])


def firth(x, y, iters=200):
    """Firth's penalised logistic regression. Returns (coefficients, covariance, penalised log-likelihood, fitted risks); constant first."""
    xx = np.column_stack([np.ones(len(x)), np.asarray(x, float)])
    y = np.asarray(y, float)
    b = np.zeros(xx.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-xx @ b))
        w = p * (1 - p)
        inv = np.linalg.inv(xx.T @ (xx * w[:, None]) + 1e-10 * np.eye(xx.shape[1]))
        xw = xx * np.sqrt(w)[:, None]
        h = np.einsum("ij,jk,ik->i", xw, inv, xw)
        step = inv @ (xx.T @ (y - p + h * (0.5 - p)))
        step = np.clip(step, -5, 5)
        b += step
        if np.abs(step).max() < 1e-9:
            break
    p = np.clip(1 / (1 + np.exp(-xx @ b)), 1e-12, 1 - 1e-12)
    w = p * (1 - p)
    ll = np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)) + 0.5 * np.linalg.slogdet(xx.T @ (xx * w[:, None]))[1]
    return b, np.linalg.inv(xx.T @ (xx * w[:, None])), ll, p
