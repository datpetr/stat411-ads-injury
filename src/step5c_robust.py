"""Step 5c (part 3): robustness of the 14 main tests, and power for the null results.

(a) complete records only (no gap in the 11 predictors, no imputation), (b) the 28 unknown injuries counted all as
injured and all as not injured (imputed set 1), (c) smallest detectable differences.
Tables reports/tables/5c_robust.csv, 5c_power.csv.
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.power import NormalIndPower, TTestIndPower

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"


def prep(d):
    d = d.copy()
    d["y"] = (d.injury == "yes").astype(int)
    d["road4"] = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]), "other").where(d.roadway_type.notna())
    d["night"] = d.hour.isin([21, 22, 23, 0, 1, 2]).astype(float).where(d.hour.notna())
    d["ads2"] = (d.n_sv_contact >= 2).astype(float).where(d.n_sv_contact.notna())
    d["cp2"] = (d.n_cp_contact >= 2).astype(float).where(d.n_cp_contact.notna())
    d["cp3"] = d.n_cp_contact.clip(upper=2)
    d["park"] = (d.road4 == "parking lot").astype(float).where(d.road4.notna())
    d["moving"] = d.speed_mph.where(d.speed_mph > 0)
    return d


def two_by_two(d, x, exposed, ref):
    s = d[d[x].isin([exposed, ref])]
    t = pd.crosstab(s[x], s.y).reindex(index=[ref, exposed], columns=[0, 1], fill_value=0).values.astype(float)
    exp = stats.chi2_contingency(t, correction=False)[3]
    p = stats.chi2_contingency(t, correction=False)[1] if exp.min() >= 5 else stats.fisher_exact(t)[1]
    tt = t + 0.5 if (t == 0).any() else t
    return p, tt[1, 1] * tt[0, 0] / (tt[1, 0] * tt[0, 1])


def run(d):
    d = prep(d)
    out = {}
    out["Q1 omnibus: crash partner (5) x injury"] = (stats.chi2_contingency(pd.crosstab(d.crash_with, d.y).values, correction=False)[1], np.nan)
    for lv in ["heavy vehicle", "fixed object/animal", "vulnerable road user", "other/unknown"]:
        out[f"Q1 follow-up: {lv} vs light vehicle"] = two_by_two(d, "crash_with", lv, "light vehicle")
    out["Q2a: ADS contact 2+ vs 0-1"] = two_by_two(d.dropna(subset=["ads2"]), "ads2", 1.0, 0.0)
    out["Q2b: partner contact 2+ vs 0-1"] = two_by_two(d.dropna(subset=["cp2"]), "cp2", 1.0, 0.0)
    s = d.dropna(subset=["cp3"])
    t = pd.crosstab(s.cp3, s.y).values.astype(float)
    w = np.arange(t.shape[0], dtype=float); nt, y1 = t.sum(1), t[:, 1]; N, pb = nt.sum(), y1.sum() / nt.sum()
    z = (w @ (y1 - nt * pb)) / np.sqrt(pb * (1 - pb) * (nt @ w ** 2 - (nt @ w) ** 2 / N))
    out["Q2c: trend partner contact (0, 1, 2+)"] = (2 * stats.norm.sf(abs(z)), np.nan)
    out["Q3a: road group (4) x injury"] = (stats.chi2_contingency(pd.crosstab(d.road4, d.y).values, correction=False)[1], np.nan)
    out["Q3b: parking lot vs other roads"] = two_by_two(d.dropna(subset=["park"]), "park", 1.0, 0.0)
    out["Q3c: night (21-2 h) vs day"] = two_by_two(d.dropna(subset=["night"]), "night", 1.0, 0.0)
    for nm, v in [("Q4 model year, Welch t", "model_year"), ("Q5a speed, Welch t", "speed_mph")]:
        s = d.dropna(subset=[v]); r = stats.ttest_ind(s.loc[s.y == 1, v], s.loc[s.y == 0, v], equal_var=False)
        out[nm] = (r.pvalue, s.loc[s.y == 1, v].mean() - s.loc[s.y == 0, v].mean())
    s = d.dropna(subset=["moving", "road4"])
    out["Q5b moving speed by road, Welch ANOVA"] = (anova_oneway([s.moving[s.road4 == r].values for r in ["intersection", "other", "parking lot", "street"]],
                                                                use_var="unequal", welch_correction=True).pvalue, np.nan)
    df = pd.DataFrame(out, index=["p", "effect"]).T
    df["Holm p"] = multipletests(df.p, method="holm")[1]
    return df, len(d), int(d.y.sum())


gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
pred = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present", "speed_mph", "model_year", "hour",
        "n_sv_contact", "n_cp_contact"]
comp = gaps[gaps.injury.notna() & gaps[pred].notna().all(axis=1)]
imp = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
s1 = imp[imp.imp == 1]
known = s1[~s1.injury_imputed]
res = {}
res["main (imputed set 1, 1,716 known)"], n0, i0 = run(known)
res["complete records only"], n1, i1 = run(comp)
for lab, val in [("all 28 unknown injured", "yes"), ("all 28 unknown not injured", "no")]:
    d = s1.copy(); d.loc[d.injury_imputed, "injury"] = val
    res[lab] = run(d)[0]
sizes = {"main (imputed set 1, 1,716 known)": (n0, i0), "complete records only": (n1, i1)}

base = res["main (imputed set 1, 1,716 known)"]
rows = []
for t in base.index:
    r = {"test": t}
    for k, df in res.items():
        r[f"{k}: Holm p"] = df.loc[t, "Holm p"]
        r[f"{k}: OR / diff"] = df.loc[t, "effect"]
    r["significant in all four"] = all(df.loc[t, "Holm p"] < 0.05 for df in res.values())
    r["same conclusion as main in all"] = len({df.loc[t, "Holm p"] < 0.05 for df in res.values()}) == 1
    rows.append(r)
rob = pd.DataFrame(rows)
rob.to_csv(TABLES / "5c_robust.csv", index=False, float_format="%.5g")

# ---------- power ----------
s = known.assign(y=(known.injury == "yes").astype(int))
sd = s.speed_mph.std()
n1_, n0_ = int(s.y.sum()), int((1 - s.y).sum())
d_speed = TTestIndPower().solve_power(nobs1=n1_, ratio=n0_ / n1_, alpha=0.05, power=0.8)
pw = [{"test": "Q5a speed (injured vs not)", "smallest detectable difference (80% power)": f"{d_speed * sd:.2f} mph (d = {d_speed:.2f})",
       "observed": "+0.31 mph (g 0.03)"}]
d_my = TTestIndPower().solve_power(nobs1=n1_, ratio=n0_ / n1_, alpha=0.05, power=0.8)
pw.append({"test": "Q4 model year (injured vs not)", "smallest detectable difference (80% power)": f"{d_my * s.model_year.std():.2f} years (d = {d_my:.2f})",
           "observed": "-0.31 years (g -0.28)"})
for nm, a_, b_ in [("fixed object vs light vehicle (Q1)", ("fixed object/animal", None), None)]:
    pass
# detectable OR for two proportions: reference group injury share and sizes
def det_or(n_ref, p_ref, n_exp):
    lo, hi = 1.0, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2
        p2 = mid * p_ref / (1 - p_ref + mid * p_ref)
        pw_ = NormalIndPower().power(effect_size=2 * np.arcsin(np.sqrt(p2)) - 2 * np.arcsin(np.sqrt(p_ref)), nobs1=n_ref, ratio=n_exp / n_ref, alpha=0.05)
        lo, hi = (mid, hi) if pw_ < 0.8 else (lo, mid)
    return (lo + hi) / 2


lv = s[s.crash_with == "light vehicle"]
fx = s[s.crash_with == "fixed object/animal"]
or_fx = det_or(len(lv), lv.y.mean(), len(fx))
pw.append({"test": "Q1 fixed object vs light vehicle", "smallest detectable difference (80% power)": f"OR {or_fx:.2f} (or {1 / or_fx:.2f} in the other direction, approx.)",
           "observed": "OR 0.44, Holm p 0.11"})
pwr = pd.DataFrame(pw)
pwr.to_csv(TABLES / "5c_power.csv", index=False)

pd.set_option("display.width", 260, "display.max_columns", 30, "display.max_colwidth", 50)
print(sizes)
print(rob.round(4).to_string(index=False)); print(pwr.to_string(index=False))
