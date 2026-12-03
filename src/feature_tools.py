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

MOVEMENT = {"Stopped": "stopped/parked", "Parked": "stopped/parked", "Proceeding Straight": "straight",
            "Making Left Turn": "turning", "Making Right Turn": "turning", "Making U-Turn": "turning",
            "Changing Lanes": "lane change/merge", "Passing": "lane change/merge", "Merging": "lane change/merge",
            "Entering Traffic": "lane change/merge", "Backing": "backing/parking",
            "Parking Maneuver": "backing/parking", "Other, see Narrative": "other",
            "Lane / Road Departure": "other"}


def build_features(k):
    """The step E features from the cleaned columns (movements not in the map become "other")."""
    from confirm_tests import ROAD_GROUPS
    k = k.copy()
    k["stopped"] = (k["speed_mph"] == 0).astype(int)
    k["log_speed"] = np.log1p(k["speed_mph"])
    k["vru"] = (k["crash_with"] == "Vulnerable road user").astype(int)  # one dummy of crash_with
    k["road_group"] = k["roadway_type"].replace(ROAD_GROUPS)
    k["movement_group"] = k["sv_movement"].map(MOVEMENT)
    k.loc[k["sv_movement"].notna() & k["movement_group"].isna(), "movement_group"] = "other"  # unmapped movements
    k["ads_areas_band"] = k["n_sv_contact"].clip(upper=2)
    k["cp_areas_band"] = k["n_cp_contact"].clip(upper=2)
    k["total_areas"] = k["n_sv_contact"] + k["n_cp_contact"]
    k["no_partner_contact"] = (k["n_cp_contact"] == 0).astype(int)
    k["night"] = ((k["hour"] >= 20) | (k["hour"] <= 5)).astype(int)
    k["hour_sin"], k["hour_cos"] = np.sin(2 * np.pi * k["hour"] / 24), np.cos(2 * np.pi * k["hour"] / 24)
    k["vehicle_age"] = k["inc_year"] - k["model_year"]
    k["operator_present"] = (k["operator_type"] != "None").astype(int)  # remote alone has 7 records: one flag
    k["company_group"] = k["reporting_entity"].map({"Waymo LLC": "Waymo", "Zoox, Inc.": "Zoox"}).fillna("other")
    return k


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
