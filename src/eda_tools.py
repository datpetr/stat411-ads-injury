"""Helpers for the exploratory analysis: association with a 0/1 outcome."""
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, norm


def wilson(k: float, n: float, level: float = 0.95) -> tuple[float, float]:
    """Wilson confidence interval for a share k / n."""
    z = norm.ppf(0.5 + level / 2)
    p = k / n
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centre - half, centre + half


def chi_square_report(x: pd.Series, y: pd.Series, seed: int, reps: int = 10_000) -> dict:
    """Chi-square test of x against 0/1 y, Cramer's V and a permutation p-value."""
    table = pd.crosstab(x, y)
    chi2, p, dof, expected = chi2_contingency(table, correction=False)
    codes = pd.factorize(x)[0]
    yy = y.to_numpy(dtype=float)
    n_level = np.bincount(codes)
    share = yy.mean()

    def stat(v):
        m = np.bincount(codes, weights=v)
        return (((m - n_level * share) ** 2) / (n_level * share * (1 - share))).sum()

    rng = np.random.default_rng(seed)
    hits = sum(stat(rng.permutation(yy)) >= chi2 - 1e-9 for _ in range(reps))
    return {"levels": table.shape[0], "n": int(table.to_numpy().sum()), "chi2": chi2, "df": dof,
            "p_chi2": p, "p_permutation": (hits + 1) / (reps + 1),
            "cramers_v": float(np.sqrt(chi2 / table.to_numpy().sum())),
            "cells_expected_below_5": float((expected < 5).mean())}


def odds_ratios(x: pd.Series, y: pd.Series, reference: str, min_n: int = 20) -> pd.DataFrame:
    """Odds ratio of y = 1 for each level against the reference level, with 95% interval."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    c = d[d["x"] == reference]["y"]
    rows = []
    for level, g in d.groupby("x"):
        if level == reference or len(g) < min_n:
            continue
        a, b = g["y"].sum(), (1 - g["y"]).sum()
        cc, dd = c.sum(), (1 - c).sum()
        fixed = min(a, b, cc, dd) == 0  # add 0.5 to every cell when one is empty
        a, b, cc, dd = (v + 0.5 * fixed for v in (a, b, cc, dd))
        or_ = a * dd / (b * cc)
        se = np.sqrt(1 / a + 1 / b + 1 / cc + 1 / dd)
        rows.append({"level": level, "records": len(g), "injury_rate": g["y"].mean(),
                     "odds_ratio": or_, "ci_low": np.exp(np.log(or_) - 1.96 * se),
                     "ci_high": np.exp(np.log(or_) + 1.96 * se), "zero_cell_correction": fixed})
    return pd.DataFrame(rows)


def gamma_somers(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    """Goodman-Kruskal gamma and Somers' d (y given x) for an ordered x (sorted levels) against 0/1 y."""
    from scipy.stats import somersd
    t = pd.crosstab(x, y).sort_index().to_numpy()
    conc = sum(t[i, 1] * t[j, 0] for i in range(len(t)) for j in range(i))  # higher x, y = 1
    disc = sum(t[i, 0] * t[j, 1] for i in range(len(t)) for j in range(i))
    return (conc - disc) / (conc + disc), somersd(t).statistic


def cramers_v_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Cramer's V between every pair of categorical columns."""
    cols = list(df.columns)
    out = pd.DataFrame(np.eye(len(cols)), index=cols, columns=cols)
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            t = pd.crosstab(df[a], df[b])
            chi2 = chi2_contingency(t, correction=False)[0]
            out.loc[a, b] = out.loc[b, a] = np.sqrt(chi2 / (t.to_numpy().sum() * (min(t.shape) - 1)))
    return out


def restore_dropped(d):
    """Add back within_odd and inc_month from the raw file: C1 and C2 are the evidence for dropping them."""
    import pandas as pd

    from area_groups import latest_raw

    raw = latest_raw().loc[d["report_id"]]
    odd = raw["Within ODD?"].str.strip()
    d["within_odd"] = odd.map({"Yes": "yes", "No, see Narrative": "no", "Exiting ODD": "no"}).to_numpy()
    d["inc_month"] = pd.to_datetime(raw["Incident Date"].replace("", pd.NA), format="%b-%Y").dt.month.to_numpy()
    return d
