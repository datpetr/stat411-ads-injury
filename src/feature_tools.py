"""Shared pieces of steps E to G: feature lists, the design matrix and redundancy checks."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

NOMINAL = ["crash_with", "road_group", "movement_group", "company_group"]
BINARY = ["stopped", "night", "no_partner_contact", "operator_present"]
ORDINAL = ["ads_areas_band", "cp_areas_band"]
NUMERIC = ["log_speed", "vehicle_age", "total_areas", "hour_sin", "hour_cos"]
FEATURES = NOMINAL + BINARY + ORDINAL + NUMERIC


def nominal(data, c):
    """A feature is nominal if listed as such or stored as text (e.g. the contact-area bands of step F)."""
    return c in NOMINAL or not pd.api.types.is_numeric_dtype(data[c])


def references(train):
    """Reference level of each nominal feature: its most common level in the training data."""
    return {c: train[c].value_counts().idxmax() for c in train.columns if nominal(train, c)}


def design(data, cols, refs):
    """Dummies for nominal features (reference level left out), the rest as numbers."""
    parts = []
    for c in cols:
        if nominal(data, c):
            levels = sorted(lv for lv in data[c].unique() if lv != refs[c])
            parts.append(pd.DataFrame({f"{c}={lv}": (data[c] == lv).astype(float) for lv in levels}, index=data.index))
        else:
            parts.append(data[[c]].astype(float))
    return pd.concat(parts, axis=1)


def groups_of(columns):
    """Map each design column back to its feature."""
    return [c.split("=")[0] for c in columns]


def loglik(y, x):
    """Log-likelihood of a logistic model (intercept added)."""
    xx = sm.add_constant(x, has_constant="add") if x is not None and x.shape[1] else np.ones((len(y), 1))
    return sm.Logit(y, xx).fit(disp=0, method="lbfgs", maxiter=500).llf


def lr_add(y, x_base, x_new):
    """Likelihood-ratio test of adding x_new to a model with x_base."""
    full = pd.concat([x_base, x_new], axis=1)
    stat = 2 * (loglik(y, full) - loglik(y, x_base))
    return stats.chi2.sf(stat, x_new.shape[1])


def parallel_analysis(z, rng, reps=100):
    """Number of components whose eigenvalue beats the 95th percentile of column-shuffled data."""
    eig = np.sort(np.linalg.eigvalsh(np.corrcoef(z, rowvar=False)))[::-1]
    null = np.empty((reps, z.shape[1]))
    for r in range(reps):
        s = np.column_stack([rng.permutation(col) for col in z.T])
        null[r] = np.sort(np.linalg.eigvalsh(np.corrcoef(s, rowvar=False)))[::-1]
    cut = np.percentile(null, 95, axis=0)
    above = eig > cut
    return int(np.argmin(above)) if not above.all() else len(eig), eig, cut


def gvif(x):
    """Generalized VIF per feature (Fox and Monette), and GVIF^(1/(2 df)) to compare with sqrt(VIF)."""
    r = np.corrcoef(x.to_numpy(), rowvar=False)
    g = np.array(groups_of(x.columns))
    det_all = np.linalg.det(r)
    rows = []
    for f in dict.fromkeys(g):
        i, j = np.where(g == f)[0], np.where(g != f)[0]
        v = np.linalg.det(r[np.ix_(i, i)]) * np.linalg.det(r[np.ix_(j, j)]) / det_all
        rows.append({"feature": f, "df": len(i), "gvif": v, "gvif_adj": v ** (1 / (2 * len(i)))})
    return pd.DataFrame(rows)
