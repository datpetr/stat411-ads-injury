"""Missing-data helpers. Little's test adapted from the STAT467 project (module 01)."""
import numpy as np
import pandas as pd
from scipy.stats import chi2

EM_TOL = 1e-6
EM_MAX_ITER = 500


def em_mean_cov(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """EM estimate of the mean vector and covariance matrix, NaN = missing."""
    n, k = x.shape
    mu = np.nanmean(x, axis=0)
    sigma = np.diag(np.nanvar(x, axis=0))
    for _ in range(EM_MAX_ITER):
        sum_x = np.zeros(k)
        sum_xx = np.zeros((k, k))
        for i in range(n):
            obs = ~np.isnan(x[i])
            mis = ~obs
            filled = x[i].copy()
            extra = np.zeros((k, k))
            if mis.any():
                s_oo = sigma[np.ix_(obs, obs)]
                s_mo = sigma[np.ix_(mis, obs)]
                reg = s_mo @ np.linalg.inv(s_oo)
                filled[mis] = mu[mis] + reg @ (x[i, obs] - mu[obs])
                extra[np.ix_(mis, mis)] = sigma[np.ix_(mis, mis)] - reg @ s_mo.T
            sum_x += filled
            sum_xx += np.outer(filled, filled) + extra
        new_mu = sum_x / n
        new_sigma = sum_xx / n - np.outer(new_mu, new_mu)
        change = np.abs(new_mu - mu).max()
        mu, sigma = new_mu, new_sigma
        if change < EM_TOL:
            break
    return mu, sigma


def little_mcar_test(df: pd.DataFrame) -> tuple[float, int, float, int]:
    """Little's MCAR test on numeric columns. Returns chi2, df, p-value, number of patterns."""
    x = df.to_numpy(dtype=float)
    mu, sigma = em_mean_cov(x)
    patterns = pd.Series(map(tuple, ~np.isnan(x)))
    statistic = 0.0
    dof = -x.shape[1]
    for pattern, rows in patterns.groupby(patterns):
        obs = np.array(pattern)
        if not obs.any():
            continue
        diff = x[np.ix_(rows.index, np.flatnonzero(obs))].mean(axis=0) - mu[obs]
        statistic += len(rows) * diff @ np.linalg.inv(sigma[np.ix_(obs, obs)]) @ diff
        dof += int(obs.sum())
    return float(statistic), dof, float(chi2.sf(statistic, dof)), patterns.nunique()
