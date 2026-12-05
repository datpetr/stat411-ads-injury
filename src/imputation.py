"""Imputation of categorical predictors. Fit on training rows, apply to any rows.

The outcome (injury) is never used as an input.
"""
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neighbors import NearestNeighbors

CATEGORICAL = ["crash_with", "roadway_type", "sv_movement", "weather", "operator_present", "within_odd"]
NUMERIC = ["speed_mph", "model_year", "hour", "inc_month", "n_sv_contact", "n_cp_contact"]


class CategoricalImputer:
    """Fill missing categorical values with 'mode', 'knn' or 'logistic'."""

    def __init__(self, columns, method="knn", k=5):
        self.columns, self.method, self.k = list(columns), method, k

    def _features(self, df, target):
        """One-hot other categoricals (missing = all zeros) and standardized numerics."""
        parts = [(df[c].to_numpy()[:, None] == np.array(self.levels_[c])).astype(float)
                 for c in CATEGORICAL if c != target]
        num = ((df[NUMERIC] - self.mean_) / self.std_).fillna(0)  # missing number = mean
        return np.hstack(parts + [num.to_numpy(dtype=float)])

    def fit(self, train):
        self.levels_ = {c: sorted(train[c].dropna().unique()) for c in CATEGORICAL}
        self.mean_, self.std_ = train[NUMERIC].mean(), train[NUMERIC].std().replace(0, 1)
        self.state_ = {}
        for c in self.columns:
            known = train[train[c].notna()]
            x, y = self._features(known, c), known[c].to_numpy()
            if self.method == "mode":
                self.state_[c] = Counter(y).most_common(1)[0][0]
            elif self.method == "knn":
                self.state_[c] = (NearestNeighbors(n_neighbors=self.k).fit(x), y)
            else:
                self.state_[c] = LogisticRegression(max_iter=2000).fit(x, y)
        return self

    def transform(self, df):
        out = df.copy()
        for c in self.columns:
            rows = out[c].isna()
            if not rows.any():
                continue
            x = self._features(out[rows], c)
            if self.method == "mode":
                out.loc[rows, c] = self.state_[c]
            elif self.method == "knn":
                nn, y = self.state_[c]
                idx = nn.kneighbors(x, return_distance=False)
                out.loc[rows, c] = [Counter(y[i]).most_common(1)[0][0] for i in idx]
            else:
                out.loc[rows, c] = self.state_[c].predict(x)
        return out


class NumericImputer:
    """Fill missing numbers with 'mean', 'regression', 'knn' or 'pmm' (predictive mean matching).

    PMM predicts the value by regression, then copies the real value of one of the k complete
    rows whose predictions are closest. Categorical inputs must be complete.
    """

    def __init__(self, columns, method="pmm", k=5, seed=411):
        self.columns, self.method, self.k, self.seed = list(columns), method, k, seed

    def _features(self, df, target):
        cats = [(df[c].to_numpy()[:, None] == np.array(self.levels_[c])).astype(float)
                for c in CATEGORICAL]
        others = [c for c in NUMERIC if c != target]
        num = ((df[others] - self.mean_[others]) / self.std_[others]).fillna(0)
        return np.hstack(cats + [num.to_numpy(dtype=float)])

    def fit(self, train):
        self.levels_ = {c: sorted(train[c].dropna().unique()) for c in CATEGORICAL}
        self.mean_, self.std_ = train[NUMERIC].mean(), train[NUMERIC].std().replace(0, 1)
        self.state_ = {}
        for c in self.columns:
            known = train[train[c].notna()]
            x, y = self._features(known, c), known[c].to_numpy(dtype=float)
            if self.method == "mean":
                self.state_[c] = y.mean()
            elif self.method == "knn":
                self.state_[c] = (NearestNeighbors(n_neighbors=self.k).fit(x), y)
            else:
                model = LinearRegression().fit(x, y)
                self.state_[c] = (model, y, model.predict(x))
        return self

    def transform(self, df):
        out = df.copy()
        rng = np.random.default_rng(self.seed)
        for c in self.columns:
            rows = out[c].isna()
            if not rows.any():
                continue
            x = self._features(out[rows], c)
            if self.method == "mean":
                out.loc[rows, c] = self.state_[c]
            elif self.method == "knn":
                nn, y = self.state_[c]
                out.loc[rows, c] = y[nn.kneighbors(x, return_distance=False)].mean(axis=1)
            elif self.method == "regression":
                model, y, _ = self.state_[c]
                out.loc[rows, c] = np.clip(model.predict(x), y.min(), y.max())
            else:
                model, y, known_pred = self.state_[c]
                nearest = [np.argsort(np.abs(known_pred - p))[: self.k] for p in model.predict(x)]
                out.loc[rows, c] = [y[rng.choice(n)] for n in nearest]
        return out
