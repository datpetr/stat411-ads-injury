"""Step 8 tools: one final model (input set, optional reduction, penalty, balancing), fitted on the whole training part and used later on other records.

Fitting uses training records only: reference levels, scaling, PCA/FAMD, resampling, penalty tuning (5 inner folds) and the threshold.
"""
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_curve
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

import step7d_balancing as bal
from feature_tools import parallel_analysis
from step6_tools import SEED
from step7_tools import FULL, SETS, make_design
from step8a_reduction import FAMD

CGRID = np.logspace(-3, 1.5, 25)
L1 = {"Ridge": [0.0], "Lasso": [1.0], "Elastic Net": [0.1, 0.25, 0.5, 0.75, 0.9]}


def fit_model(x, y, c, l1, weight=None, scale=True):
    """(scaler or None, logistic model); c = inf means no penalty; saga for any penalty."""
    sc = StandardScaler().fit(x) if scale else None
    z = sc.transform(x) if scale else x
    m = (LogisticRegression(C=c, l1_ratio=l1, solver="saga", max_iter=5000, tol=1e-5, class_weight=weight) if np.isfinite(c)
         else LogisticRegression(C=np.inf, max_iter=3000, class_weight=weight))
    return sc, m.fit(z, y)


def proba(sc, m, x):
    return m.predict_proba(sc.transform(x) if sc is not None else x)[:, 1]


def tune_log_loss(x, y, model, scale):
    """Best (C, l1) by mean log-loss over 5 inner folds."""
    inner = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(x, y))
    best = (np.inf, None)
    for l1 in L1[model]:
        for c in CGRID:
            ll = np.mean([log_loss(y[b], proba(*fit_model(x[a], y[a], c, l1, scale=scale), x[b]), labels=[0, 1]) for a, b in inner])
            if ll < best[0]:
                best = (ll, (c, l1))
    return best[1]


def youden(y, p):
    fpr, tpr, thr = roc_curve(y, p)
    return float(thr[np.argmax(tpr - fpr)])


class Final:
    """cols: input set; reducer: None, 'PCA' or 'FAMD'; model: 'Logistic', 'Ridge', 'Lasso', 'Elastic Net'; version: Imbalanced, Class weights, SMOTE-NC, ROSE."""

    def __init__(self, inp, reducer, model, version="Imbalanced"):
        self.inp, self.reducer, self.model, self.version = inp, reducer, model, version

    def inputs(self, other):
        """Model input of another data frame, from training-part objects."""
        x, xo = make_design(self.train, other, SETS[self.inp])
        if self.reducer == "PCA":
            return self.pca.transform(self.zsc.transform(xo))[:, :self.k]
        if self.reducer == "FAMD":
            return self.famd.transform(other)
        return xo.to_numpy()

    def fit(self, train, y):
        self.train, self.y = train.reset_index(drop=True), np.asarray(y)
        x, _ = make_design(self.train, self.train, SETS[self.inp])
        bal.AGE = list(x.columns).index("vehicle_age")
        bal.CAT = [j for j in range(x.shape[1]) if j != bal.AGE]
        if self.reducer == "PCA":
            self.zsc = StandardScaler().fit(x)
            z = self.zsc.transform(x)
            self.pca = PCA().fit(z)
            self.k = max(parallel_analysis(z, np.random.default_rng(SEED), reps=100)[0], 1)
        elif self.reducer == "FAMD":
            self.famd = FAMD().fit(self.train)
            self.k = self.famd.k
        xa = self.inputs(self.train)
        scale = self.reducer is None
        inner = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(xa, self.y))
        self.oof = np.zeros(len(self.y))
        if self.version in ("SMOTE-NC", "ROSE"):
            (self.c, self.l1, self.ratio), _, _ = bal.tune(self.version, self.model, xa, self.y)
            for a, b in inner:
                self.oof[b] = bal.fit_predict(self.version, self.c, self.l1, self.ratio, xa[a], self.y[a], xa[b], SEED)
            xr, yr = bal.resample(self.version, xa, self.y, self.ratio, SEED)
            self.sc, self.m = fit_model(xr, yr, self.c, self.l1)
        else:
            self.ratio = np.nan
            weight = "balanced" if self.version == "Class weights" else None
            if self.model == "Logistic":
                self.c, self.l1 = np.inf, 0.0
            else:
                self.c, self.l1 = tune_log_loss(xa, self.y, self.model, scale)
            for a, b in inner:
                self.oof[b] = proba(*fit_model(xa[a], self.y[a], self.c, self.l1, weight, scale), xa[b])
            self.sc, self.m = fit_model(xa, self.y, self.c, self.l1, weight, scale)
        self.threshold = youden(self.y, self.oof)
        return self

    def predict(self, other):
        return proba(self.sc, self.m, self.inputs(other))
