"""Shared pieces of step F: pipelines, ROSE, threshold choice, metrics and the corrected t-test."""
from pathlib import Path

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTEN, SMOTENC
from imblearn.pipeline import Pipeline
from imblearn import FunctionSampler
from scipy import stats
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score, brier_score_loss,
                             cohen_kappa_score, f1_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold, cross_val_predict
from sklearn.preprocessing import StandardScaler

from feature_tools import NOMINAL, NUMERIC, design, parallel_analysis, references

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
CAND = pd.read_csv(ROOT / "reports/tables/14_candidates.csv")["feature"].tolist()  # the 10 candidates of step E
# Total contact areas failed the linearity check (src/18_logistic.py), so the models use 3 bands
SELECTED = ["crash_with", "road_group", "company_group", "night", "areas_group"]
ALL = [c if c != "total_areas" else "areas_group" for c in CAND]
CATEGORICAL = set(NOMINAL) | {"night", "operator_present", "ads_areas_band", "areas_group"}  # categories for SMOTE-NC


def prepare(d):
    """Records with the contact-area bands: 1 or fewer, 2, 3 or more."""
    d = d.copy()
    d["areas_group"] = pd.cut(d["total_areas"], [-1, 1, 2, 99], labels=["0-1", "2", "3+"]).astype(str)
    return d
C_GRID = np.logspace(-3, 2, 20)  # C = 1 / lambda
L1_RATIOS = [0.1, 0.25, 0.5, 0.75, 0.9]


def outer_folds():
    """The 15 outer folds of step E (5 folds x 3 repeats, seed 411)."""
    return RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)


class Design(BaseEstimator, TransformerMixin):
    """Dummy design of the given features; reference levels and columns fixed on the training data."""

    def __init__(self, cols):
        self.cols = cols

    def fit(self, data, y=None):
        self.refs_ = references(data)
        self.columns_ = design(data, self.cols, self.refs_).columns
        return self

    def transform(self, data):
        return design(data, self.cols, self.refs_).reindex(columns=self.columns_, fill_value=0.0).to_numpy()


class Select(BaseEstimator, TransformerMixin):
    """Keep only the features of this input set (so the sampler sees nothing else)."""

    def __init__(self, cols):
        self.cols = cols

    def fit(self, data, y=None):
        return self

    def transform(self, data):
        return data[self.cols]


class PAPCA(BaseEstimator, TransformerMixin):
    """PCA keeping the number of components chosen by parallel analysis on the training data."""

    def __init__(self, seed=SEED):
        self.seed = seed

    def fit(self, z, y=None):
        self.k_ = max(1, parallel_analysis(z, np.random.default_rng(self.seed))[0])
        self.pca_ = PCA(n_components=self.k_).fit(z)
        return self

    def transform(self, z):
        return self.pca_.transform(z)


def rose(x, y, seed=SEED):
    """ROSE: smoothed bootstrap to a 50:50 sample of the same size; Gaussian noise on numeric columns only
    (bandwidth as in the R package ROSE), categorical columns copied unchanged."""
    rng = np.random.default_rng(seed)
    num = [c for c in x.columns if c not in CATEGORICAL]
    n, d = len(x), max(len(num), 1)
    parts, labels = [], []
    for cls, size in [(0, n - n // 2), (1, n // 2)]:
        g = x[y == cls]
        pick = g.iloc[rng.integers(0, len(g), size)].copy()
        h = (4 / ((d + 2) * len(g))) ** (1 / (d + 4))
        for c in num:
            pick[c] = pick[c] + rng.normal(0, h * g[c].std(ddof=1), size)
        parts.append(pick)
        labels.append(np.full(size, cls))
    return pd.concat(parts, ignore_index=True), np.concatenate(labels)


def sampler(kind, cols, seed=SEED):
    """The balancing step placed before the design, on the raw features."""
    if kind == "SMOTE-NC":  # SMOTE-N (value difference metric) when every feature is categorical
        cat = [c for c in cols if c in CATEGORICAL]
        if len(cat) == len(cols):
            return SMOTEN(k_neighbors=5, random_state=seed)
        return SMOTENC(categorical_features=cat, k_neighbors=5, random_state=seed)
    if kind == "ROSE":
        return FunctionSampler(func=rose, validate=False, kw_args={"seed": seed})
    return "passthrough"


def model(inputs, penalty, balance, seed=SEED):
    """Pipeline: [sampler] -> design -> scale -> [PCA] -> logistic regression; returns (pipeline, grid)."""
    cols = {"selected": SELECTED, "all": ALL, "PCA": CAND}[inputs]  # PCA keeps the step E inputs
    weight = "balanced" if balance == "cost-sensitive" else None
    lr = {"none": LogisticRegression(C=np.inf, max_iter=5000, class_weight=weight),
          "Ridge": LogisticRegression(l1_ratio=0.0, max_iter=5000, class_weight=weight),
          "Lasso": LogisticRegression(l1_ratio=1.0, solver="liblinear", max_iter=5000, class_weight=weight),
          "Elastic Net": LogisticRegression(solver="saga", max_iter=5000, tol=1e-3, class_weight=weight)}[penalty]
    steps = [("select", Select(cols)), ("sample", sampler(balance, cols, seed)), ("design", Design(cols)),
             ("scale", StandardScaler())]
    if inputs == "PCA":
        steps.append(("pca", PAPCA(seed)))
    steps.append(("lr", lr))
    grid = {}
    if penalty != "none":
        grid["lr__C"] = C_GRID
    if penalty == "Elastic Net":
        grid["lr__l1_ratio"] = L1_RATIOS
    if balance == "SMOTE-NC":
        grid["sample__sampling_strategy"] = [0.5, 1.0]
    return Pipeline(steps), grid


def youden(y, p):
    """Threshold that maximizes sensitivity + specificity - 1."""
    fpr, tpr, thr = roc_curve(y, p)
    return float(thr[np.argmax(tpr - fpr)])


def calibration(y, p):
    """Calibration intercept and slope: logistic regression of y on logit(p) (ideal: 0 and 1)."""
    import statsmodels.api as sm
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    slope = sm.Logit(y, sm.add_constant(lp)).fit(disp=0).params[1]
    intercept = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial(), offset=lp).fit().params[0]
    return intercept, slope


def metrics(y, p, thr):
    """Threshold-free and threshold-based scores of predicted probabilities p."""
    yhat = (p >= thr).astype(int)
    tn, fp, fn, tp = pd.crosstab(pd.Categorical(y, [0, 1]), pd.Categorical(yhat, [0, 1])).to_numpy().ravel()
    ci, cs = calibration(y, p)
    return {"auc": roc_auc_score(y, p), "avg_precision": average_precision_score(y, p), "brier": brier_score_loss(y, p),
            "calib_intercept": ci, "calib_slope": cs, "threshold": thr,
            "sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp), "kappa": cohen_kappa_score(y, yhat),
            "f1": f1_score(y, yhat, zero_division=0), "balanced_accuracy": balanced_accuracy_score(y, yhat),
            "accuracy": accuracy_score(y, yhat)}


def fit_tuned(pipe, grid, x, y, seed):
    """Tune on inner 5-fold CV by log-loss, then choose the threshold from inner out-of-fold predictions."""
    inner = StratifiedKFold(5, shuffle=True, random_state=seed)
    if grid:
        gs = GridSearchCV(pipe, grid, scoring="neg_log_loss", cv=inner, error_score="raise", n_jobs=-1).fit(x, y)
        best, params = gs.best_estimator_, gs.best_params_
    else:
        best, params = clone(pipe).fit(x, y), {}
    oof = cross_val_predict(clone(best), x, y, cv=inner, method="predict_proba")[:, 1]
    return best, params, youden(y, oof)


def firth_fit(x, y, iters=100):
    """Firth's penalized likelihood logistic regression (Newton steps with the hat-matrix adjustment);
    returns the coefficients (constant first) and their standard errors."""
    import statsmodels.api as sm
    xx = sm.add_constant(x, has_constant="add").to_numpy(float)
    b = np.zeros(xx.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-xx @ b))
        w = p * (1 - p)
        inv = np.linalg.inv(xx.T @ (xx * w[:, None]))
        xw = xx * np.sqrt(w)[:, None]
        h = np.einsum("ij,jk,ik->i", xw, inv, xw)
        step = inv @ (xx.T @ (y - p + h * (0.5 - p)))
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return pd.Series(b, index=["const"] + list(x.columns)), np.sqrt(np.diag(inv))


def delong_parts(y, s):
    """DeLong structural components of the AUC."""
    pos, neg = s[y == 1], s[y == 0]
    psi = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    return psi.mean(axis=1), psi.mean(axis=0)


def delong_ci(y, s):
    """AUC with its DeLong 95% interval."""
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


def corrected_t(diff, n_train, n_test):
    """Nadeau-Bengio corrected t-test for repeated CV."""
    var = np.var(diff, ddof=1) * (1 / len(diff) + n_test / n_train)
    t = np.mean(diff) / np.sqrt(var)
    return t, 2 * stats.t.sf(abs(t), len(diff) - 1)
