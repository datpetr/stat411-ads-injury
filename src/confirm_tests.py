"""The 12 main tests of step D as one function, for reruns on other data (sensitivity, replication).

Same rules as 08_confirmatory.py: chi-square if expected counts allow it, else Fisher (2 x 2) or a
resampled p-value (larger tables); Welch t for the means; Holm over the 12 tests.
"""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

ROAD_GROUPS = {"parking lot": "Parking", "parking garage": "Parking", "street": "Street/other",
               "traffic circle": "Street/other", "unpaved road": "Street/other"}


def prepare(d, injury_unknown=None):
    """Records with known injury and a 0/1 outcome; unknown injury kept as 1 or 0 if asked."""
    d = d.copy()
    if injury_unknown is not None:
        d.loc[d["injury"].isna(), "injury"] = "yes" if injury_unknown == 1 else "no"
    k = d.dropna(subset=["injury"]).copy()
    k["y"] = (k["injury"] == "yes").astype(int)
    k["road_group"] = k["roadway_type"].replace(ROAD_GROUPS)
    return k


def odds_ratio(t):
    """Odds ratio and Woolf 95% interval; 0.5 added to every cell only if a cell is 0."""
    c = t + 0.5 * (t.min() == 0)
    or_ = c[0, 0] * c[1, 1] / (c[0, 1] * c[1, 0])
    se = np.sqrt((1 / c).sum())
    return or_, np.exp(np.log(or_) - 1.96 * se), np.exp(np.log(or_) + 1.96 * se)


def chi_square_groups(data, col, rng, B=10_000):
    """Omnibus test over several groups; resampled p-value if Cochran's rule fails."""
    data = data.dropna(subset=[col])
    t = pd.crosstab(data[col], data["y"])
    chi2, p, dof, exp = stats.chi2_contingency(t, correction=False)
    cochran = exp.min() >= 1 and (exp < 5).mean() <= 0.2
    if not cochran:
        g = pd.Categorical(data[col]).codes
        y = data["y"].to_numpy()
        n, ybar = np.bincount(g), y.mean()
        e1, e0 = n * ybar, n * (1 - ybar)
        sims = np.empty(B)
        for i in range(B):
            o1 = np.bincount(g, weights=rng.permutation(y), minlength=len(n))
            sims[i] = ((o1 - e1) ** 2 / e1 + ((n - o1) - e0) ** 2 / e0).sum()
        p = (np.sum(sims >= chi2) + 1) / (B + 1)
    return {"test": f"chi-square, df {dof}" + ("" if cochran else ", resampled p"), "statistic": chi2, "p": p,
            "effect": np.sqrt(chi2 / t.to_numpy().sum()), "effect_low": np.nan, "effect_high": np.nan,
            "measure": "Cramer's V", "n": len(data), "injuries": int(data["y"].sum())}


def two_groups(data, flag):
    """Injury share in two groups: chi-square if all expected counts >= 5, else Fisher exact."""
    keep = flag.notna()
    data, flag = data[keep], flag[keep].astype(bool)
    y = data["y"]
    t = np.array([[(flag & (y == 1)).sum(), (flag & (y == 0)).sum()],
                  [(~flag & (y == 1)).sum(), (~flag & (y == 0)).sum()]], dtype=float)
    chi2, p, _, exp = stats.chi2_contingency(t, correction=False)
    fisher = exp.min() < 5
    or_, lo, hi = odds_ratio(t)
    return {"test": "Fisher exact" if fisher else "chi-square, df 1", "statistic": np.nan if fisher else chi2,
            "p": stats.fisher_exact(t)[1] if fisher else p, "effect": or_, "effect_low": lo, "effect_high": hi,
            "measure": "odds ratio", "n": int(t.sum()), "injuries": int(t[:, 0].sum()), "table": t}


def welch(data, col):
    """Welch t-test of the mean, injury against no injury, with the large-sample rule."""
    g1 = data.loc[data["y"] == 1, col].dropna().to_numpy(float)
    g0 = data.loc[data["y"] == 0, col].dropna().to_numpy(float)
    tt = stats.ttest_ind(g1, g0, equal_var=False)
    ci = tt.confidence_interval()
    big = len(g1) > 25 * stats.skew(g1) ** 2 and len(g0) > 25 * stats.skew(g0) ** 2
    return {"test": f"Welch t, df {tt.df:.0f}", "statistic": tt.statistic, "p": tt.pvalue,
            "effect": g1.mean() - g0.mean(), "effect_low": ci.low, "effect_high": ci.high,
            "measure": "difference in means", "n": len(g1) + len(g0), "injuries": len(g1),
            "large_sample_rule": big}


def main_tests(k, seed=411):
    """The 12 main tests on a prepared table; Holm over the 12."""
    rng = np.random.default_rng(seed)
    cars = k[k["crash_with"] == "light vehicle"]
    road = k[k["roadway_type"].notna()]
    rows = [
        ("crash partner, 5 groups", chi_square_groups(k, "crash_with", rng)),
        ("vulnerable road user vs others", two_groups(k, k["crash_with"] == "vulnerable road user")),
        ("road, 4 groups", chi_square_groups(road, "road_group", rng)),
        ("parking vs other roads", two_groups(road, road["road_group"] == "Parking")),
        ("2+ ADS contact areas, all", two_groups(k, k["n_sv_contact"] >= 2)),
        ("2+ ADS contact areas, light vehicle", two_groups(cars, cars["n_sv_contact"] >= 2)),
        ("2+ partner contact areas, all", two_groups(k, k["n_cp_contact"] >= 2)),
        ("2+ partner contact areas, light vehicle", two_groups(cars, cars["n_cp_contact"] >= 2)),
        ("speed 0 vs moving", two_groups(k, (k["speed_mph"] == 0).where(k["speed_mph"].notna()))),
        ("model year", welch(k, "model_year")),
        ("hour", welch(k, "hour")),
        ("moving speed", welch(k[k["speed_mph"] > 0], "speed_mph")),
    ]
    res = pd.DataFrame([{"question": q, **r} for q, r in rows])
    res["p_holm"] = multipletests(res["p"], method="holm")[1]
    res["significant_holm"] = res["p_holm"] < 0.05
    return res
