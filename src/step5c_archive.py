"""Step 5c (part 2): replication of the 14 main tests on the archive file (2021-2025, crashes not in the current file).

Each test uses the records where its own variables are known (no imputation). Own Holm family of 14.
A result replicates if the direction is the same and the archive Holm p < 0.05.
Tables reports/tables/5c_archive.csv.
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"

a = pd.read_csv(DATA / "sgo_ads_clean_archive.csv", keep_default_na=False, na_values=[""])
a = a[a.injury.notna()].copy()
a["y"] = (a.injury == "yes").astype(int)
a["road4"] = a.roadway_type.where(a.roadway_type.isin(["street", "intersection", "parking lot"]), "other").where(a.roadway_type.notna())
a["night"] = a.hour.isin([21, 22, 23, 0, 1, 2]).astype(float).where(a.hour.notna())
a["ads2"] = (a.n_sv_contact >= 2).astype(float).where(a.n_sv_contact.notna())
a["cp2"] = (a.n_cp_contact >= 2).astype(float).where(a.n_cp_contact.notna())
a["cp3"] = a.n_cp_contact.clip(upper=2)
a["park"] = (a.road4 == "parking lot").astype(float).where(a.road4.notna())
a["moving"] = a.speed_mph.where(a.speed_mph > 0)


def or_ci(t):
    t = t.astype(float)
    if (t == 0).any():
        t = t + 0.5
    lo, v = np.log(t[1, 1] * t[0, 0] / (t[1, 0] * t[0, 1])), (1 / t).sum()
    return lo, np.sqrt(v)


def two_by_two(d, x, exposed, ref):
    s = d[d[x].isin([exposed, ref])]
    t = pd.crosstab(s[x], s.y).reindex(index=[ref, exposed], columns=[0, 1], fill_value=0).values
    exp = stats.chi2_contingency(t, correction=False)[3]
    if exp.min() >= 5:
        p, m = stats.chi2_contingency(t, correction=False)[1], "chi-square"
    else:
        p, m = stats.fisher_exact(t)[1], "Fisher"
    lo, se = or_ci(t)
    return {"n": int(t.sum()), "injuries": int(t[:, 1].sum()), "method": m, "p": p, "logOR": lo, "se": se}


def big(d, x):
    t = pd.crosstab(d[x], d.y).values
    chi2, p, dof, exp = stats.chi2_contingency(t, correction=False)
    return {"n": int(t.sum()), "injuries": int(t[:, 1].sum()), "method": f"chi-square df {dof}", "p": p, "stat": chi2}


def trend(d, x):
    s = d.dropna(subset=[x])
    t = pd.crosstab(s[x], s.y).values.astype(float)
    w = np.arange(t.shape[0], dtype=float)
    nt, y1 = t.sum(1), t[:, 1]
    N, pb = nt.sum(), y1.sum() / nt.sum()
    z = (w @ (y1 - nt * pb)) / np.sqrt(pb * (1 - pb) * (nt @ w ** 2 - (nt @ w) ** 2 / N))
    return {"n": int(N), "injuries": int(y1.sum()), "method": "Cochran-Armitage", "p": 2 * stats.norm.sf(abs(z)), "z": z,
            "gamma": stats.somersd(s[x], s.y).statistic}


def welch(d, var):
    s = d.dropna(subset=[var])
    x1, x0 = s.loc[s.y == 1, var].values, s.loc[s.y == 0, var].values
    r = stats.ttest_ind(x1, x0, equal_var=False)
    diff = x1.mean() - x0.mean()
    se = diff / r.statistic
    return {"n": len(s), "injuries": len(x1), "method": "Welch t", "p": r.pvalue, "diff": diff, "se": abs(se)}


rows = {}
rows["Q1 omnibus: crash partner (5) x injury"] = big(a, "crash_with")
for lv in ["heavy vehicle", "fixed object/animal", "vulnerable road user", "other/unknown"]:
    rows[f"Q1 follow-up: {lv} vs light vehicle"] = two_by_two(a, "crash_with", lv, "light vehicle")
rows["Q2a: ADS contact 2+ vs 0-1"] = two_by_two(a.dropna(subset=["ads2"]), "ads2", 1.0, 0.0)
rows["Q2b: partner contact 2+ vs 0-1"] = two_by_two(a.dropna(subset=["cp2"]), "cp2", 1.0, 0.0)
rows["Q2c: trend partner contact (0, 1, 2+)"] = trend(a, "cp3")
rows["Q3a: road group (4) x injury"] = big(a.dropna(subset=["road4"]), "road4")
rows["Q3b: parking lot vs other roads"] = two_by_two(a.dropna(subset=["park"]), "park", 1.0, 0.0)
rows["Q3c: night (21-2 h) vs day"] = two_by_two(a.dropna(subset=["night"]), "night", 1.0, 0.0)
rows["Q4 model year, Welch t"] = welch(a, "model_year")
rows["Q5a speed, Welch t"] = welch(a, "speed_mph")
s = a.dropna(subset=["moving", "road4"])
groups = [s.moving[s.road4 == r].values for r in ["intersection", "other", "parking lot", "street"]]
w = anova_oneway(groups, use_var="unequal", welch_correction=True)
rows["Q5b moving speed by road, Welch ANOVA"] = {"n": len(s), "injuries": np.nan, "method": "Welch ANOVA", "p": w.pvalue}

arch = pd.DataFrame([{"test": k, **v} for k, v in rows.items()])
arch["Holm p (archive)"] = multipletests(arch.p, method="holm")[1]

# current-file results for comparison
cur = pd.read_csv(TABLES / "5b_count_tests.csv").set_index("test")
num = pd.read_csv(TABLES / "5b_numeric_tests.csv").set_index("test")
hol = pd.read_csv(TABLES / "5b_holm.csv").set_index("test")
arch["current Holm p"] = arch.test.map(hol["Holm p"])
arch["current OR"] = arch.test.map(cur["OR"])
arch["current gamma"] = arch.test.map(cur["gamma"])
arch["current difference"] = arch.test.map({"Q4 model year, Welch t": num.loc["Q4 model year", "difference (injured - not)"],
                                           "Q5a speed, Welch t": num.loc["Q5a speed (mph)", "difference (injured - not)"]})
arch["archive OR"] = np.exp(arch.logOR)
arch["archive OR low"] = np.exp(arch.logOR - 1.96 * arch.se)
arch["archive OR high"] = np.exp(arch.logOR + 1.96 * arch.se)


def same_dir(r):
    if pd.notna(r["current OR"]) and pd.notna(r["archive OR"]):
        return (r["current OR"] > 1) == (r["archive OR"] > 1)
    if pd.notna(r["current gamma"]):
        return np.sign(r["current gamma"]) == np.sign(r["gamma"])
    if pd.notna(r["current difference"]):
        return np.sign(r["current difference"]) == np.sign(r["diff"])
    return np.nan  # omnibus tests have no direction


arch["same direction"] = arch.apply(same_dir, axis=1)
arch["replicates"] = (arch["Holm p (archive)"] < 0.05) & arch["same direction"].fillna(True).astype(bool)
arch["current significant (Holm < 0.05)"] = arch["current Holm p"] < 0.05
out = arch[["test", "n", "injuries", "method", "current Holm p", "current OR", "archive OR", "archive OR low", "archive OR high",
            "current difference", "diff", "p", "Holm p (archive)", "same direction", "current significant (Holm < 0.05)", "replicates"]]
out.to_csv(TABLES / "5c_archive.csv", index=False, float_format="%.5g")
pd.set_option("display.width", 260, "display.max_columns", 30, "display.max_colwidth", 55)
print(out.round(4).to_string(index=False))
