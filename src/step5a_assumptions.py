"""Step 5a: assumption checks for the five confirmatory questions (before any test is run).

Imputed set 1 and the known values only (no imputation). Tables 5a_*.csv, figure step5_tests/5a_qq.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.sandbox.stats.runs import runstest_1samp
from statsmodels.stats.stattools import durbin_watson

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "step5_tests"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11,
                     "figure.titlesize": 12})
BLUE, ORANGE = "#1f77b4", "#ff7f0e"

gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
imp = pd.read_csv(DATA / "sgo_ads_imputed_current.csv", keep_default_na=False, na_values=[""])


def prepare(d: pd.DataFrame) -> pd.DataFrame:
    """Groups fixed in the plan before testing."""
    d = d[d.injury.notna()].copy()
    d["y"] = (d.injury == "yes").astype(int)
    d["road4"] = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]) | d.roadway_type.isna(), "other")
    d["night"] = d.hour.isin([21, 22, 23, 0, 1, 2]).astype(float).where(d.hour.notna())
    d["ads2"] = (d.n_sv_contact >= 2).astype(float).where(d.n_sv_contact.notna())
    d["cp2"] = (d.n_cp_contact >= 2).astype(float).where(d.n_cp_contact.notna())
    d["cp3"] = d.n_cp_contact.clip(upper=2)
    d["ads3"] = d.n_sv_contact.clip(upper=2)
    d["company2"] = np.where(d.reporting_entity.isna(), None, np.where(d.reporting_entity == "waymo llc", "waymo", "other"))
    d["partner2"] = np.where(d.crash_with.isna(), None, np.where(d.crash_with == "light vehicle", "light vehicle", "other"))
    d["moving"] = d.speed_mph.where(d.speed_mph > 0)
    return d


def expected_check(question, name, x, y, source):
    t = pd.crosstab(x, y)
    exp = stats.chi2_contingency(t, correction=False)[3]
    small, tiny = (exp < 5).mean(), (exp < 1).sum()
    two = t.shape == (2, 2)
    ok = exp.min() >= 5 if two else (exp.min() >= 1 and small <= 0.2)
    rule = "all expected >= 5" if two else "Cochran: none < 1, at most 20% < 5"
    use = "chi-square" if ok else ("Fisher's exact" if two else "Monte Carlo chi-square")
    return {"question": question, "table": name, "source": source, "cells": exp.size, "min expected": round(exp.min(), 2),
            "share < 5": round(small, 2), "empty cells": int((t.values == 0).sum()), "rule": rule, "test to use": use}


def numeric_check(question, name, groups: dict, source, transform=None):
    rows = []
    for g, v in groups.items():
        v = v.dropna().astype(float)
        sk = stats.skew(v)
        sw = stats.shapiro(v) if len(v) < 5000 else stats.shapiro(v.sample(4999, random_state=411))
        r = {"question": question, "variable": name, "source": source, "group": g, "n": len(v), "mean": v.mean(), "SD": v.std(),
             "skewness": sk, "Shapiro p": sw.pvalue, "n needed (25 x skew^2)": 25 * sk ** 2,
             "large-sample rule met": len(v) > 25 * sk ** 2, "outliers |z|>4": int((np.abs((v - v.mean()) / v.std()) > 4).sum())}
        if transform is not None:
            tv = transform(v)
            r.update({"transform": transform.__name__, "skew after": stats.skew(tv), "Shapiro p after": stats.shapiro(tv).pvalue})
        rows.append(r)
    vals = [v.dropna().astype(float) for v in groups.values()]
    lev = stats.levene(*vals, center="median")
    for r in rows:
        r.update({"Levene p": lev.pvalue, "SD ratio (max/min)": max(v.std() for v in vals) / min(v.std() for v in vals)})
    return rows


def log1p_speed(v):
    return np.log1p(v)


def yeo_johnson(v):
    return pd.Series(stats.yeojohnson(v)[0], index=v.index)


def log_moving(v):
    return np.log(v)


def run(d: pd.DataFrame, source: str):
    exp_rows, num_rows = [], []
    # chi-square tables
    exp_rows += [expected_check("Q1 omnibus", "crash partner (5) x injury", d.crash_with, d.y, source),
                 expected_check("Q2a", "ADS contact 2+ x injury", d.ads2, d.y, source),
                 expected_check("Q2b", "partner contact 2+ x injury", d.cp2, d.y, source),
                 expected_check("Q2c trend", "ADS contact 0/1/2+ x injury", d.ads3, d.y, source),
                 expected_check("Q2c trend", "partner contact 0/1/2+ x injury", d.cp3, d.y, source),
                 expected_check("Q3a omnibus", "road group (4) x injury", d.road4, d.y, source),
                 expected_check("Q3c", "night x injury", d.night, d.y, source)]
    for lv in ["heavy vehicle", "fixed object/animal", "vulnerable road user", "other/unknown"]:
        s = d[d.crash_with.isin([lv, "light vehicle"])]
        exp_rows.append(expected_check("Q1 follow-up", f"{lv} vs light vehicle x injury", s.crash_with, s.y, source))
    s = d[d.road4.isin(["parking lot", "street", "intersection", "other"])]
    exp_rows.append(expected_check("Q3b", "parking lot vs other roads x injury", s.road4 == "parking lot", s.y, source))
    # numeric tests
    inj = {"injured": d.loc[d.y == 1, "model_year"], "not injured": d.loc[d.y == 0, "model_year"]}
    num_rows += numeric_check("Q4 Welch t", "model year", inj, source, None)
    sp = {"injured": d.loc[d.y == 1, "speed_mph"], "not injured": d.loc[d.y == 0, "speed_mph"]}
    num_rows += numeric_check("Q5a Welch t", "speed (mph)", sp, source, log1p_speed)
    mv = {g: v.moving for g, v in d.groupby("road4")}
    num_rows += numeric_check("Q5b ANOVA", "moving speed (mph), by road group", mv, source, log_moving)
    return pd.DataFrame(exp_rows), pd.DataFrame(num_rows)


set1 = prepare(imp)
known = prepare(gaps)
e1, n1 = run(set1, "imputed set 1")
e2, n2 = run(known, "known values only")
exp_tab, num_tab = pd.concat([e1, e2]), pd.concat([n1, n2])
exp_tab.to_csv(TABLES / "5a_expected_counts.csv", index=False)
num_tab.to_csv(TABLES / "5a_numeric_checks.csv", index=False)

# ANOVA residuals (Q5b) and the blocking interaction tests, on imputed set 1
mv = set1.dropna(subset=["moving"])
resid = mv.moving - mv.groupby("road4").moving.transform("mean")
lresid = np.log(mv.moving) - np.log(mv.moving).groupby(mv.road4).transform("mean")
anova_rows = []
for nm, r, v in (("raw", resid, mv.moving), ("log", lresid, np.log(mv.moving))):
    groups = [g.values for _, g in v.groupby(mv.road4)]
    anova_rows.append({"scale": nm, "n": len(r), "residual skewness": stats.skew(r), "residual Shapiro p": stats.shapiro(r).pvalue,
                       "Levene p (median)": stats.levene(*groups, center="median").pvalue,
                       "SD ratio": max(g.std() for g in groups) / min(g.std() for g in groups),
                       "group sizes": dict(mv.road4.value_counts())})
pd.DataFrame(anova_rows).to_csv(TABLES / "5a_anova_residuals.csv", index=False)

block = []
m1 = smf.ols("model_year ~ y * C(company2)", data=set1.dropna(subset=["company2"])).fit(cov_type="HC3")
block.append({"model": "model year ~ injury x company", "interaction p (HC3 Wald)": float(m1.wald_test("y:C(company2)[T.waymo]", scalar=True).pvalue)})
m2 = smf.ols("speed_mph ~ y * C(road4)", data=set1.dropna(subset=["road4"])).fit(cov_type="HC3")
names = [n for n in m2.params.index if n.startswith("y:")]
block.append({"model": "speed ~ injury x road group", "interaction p (HC3 Wald)": float(m2.wald_test(" , ".join(f"{n} = 0" for n in names), scalar=True).pvalue)})
pd.DataFrame(block).to_csv(TABLES / "5a_blocking_interaction.csv", index=False)

# Independence: order by year and report number; Durbin-Watson on logistic residuals, runs test, clustered errors
d = set1.copy()
d["order"] = d.report_id.str.split("-").str[1].astype(int)
d = d.sort_values(["inc_year", "order"]).reset_index(drop=True)
X = pd.DataFrame({"vru": (d.crash_with == "vulnerable road user").astype(float), "heavy": (d.crash_with == "heavy vehicle").astype(float),
                  "fixed": (d.crash_with == "fixed object/animal").astype(float), "other": (d.crash_with == "other/unknown").astype(float),
                  "parking": (d.road4 == "parking lot").astype(float), "ads2": d.ads2, "cp2": d.cp2, "night": d.night,
                  "old": (d.model_year <= 2023).astype(float), "operator": (d.operator_present == "yes").astype(float),
                  "zoox": (d.reporting_entity == "zoox, inc.").astype(float),
                  "othercomp": (~d.reporting_entity.isin(["waymo llc", "zoox, inc."])).astype(float)})
X = sm.add_constant(X)
fit = sm.Logit(d.y, X).fit(disp=0)
pearson = (d.y - fit.predict(X)) / np.sqrt(fit.predict(X) * (1 - fit.predict(X)))
dw = durbin_watson(pearson)
runs_z, runs_p = runstest_1samp(d.y.to_numpy(), cutoff=0.5, correction=True)
cl = sm.Logit(d.y, X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(d.reporting_entity)[0]})
ratio = (cl.bse / fit.bse).drop("const")
sig_change = [t for t in ratio.index if (fit.pvalues[t] < 0.05) != (cl.pvalues[t] < 0.05)]
indep = pd.DataFrame([
    {"check": "Durbin-Watson (Pearson residuals of the logistic model, records ordered by year and report number)", "value": round(dw, 3),
     "reading": "about 2 = no serial dependence; below 1.5 or above 2.5 = dependence"},
    {"check": "Wald-Wolfowitz runs test on the injury sequence", "value": f"z = {runs_z:.2f}, p = {runs_p:.3f}",
     "reading": "p >= 0.05: the sequence looks random"},
    {"check": "company-clustered standard errors / ordinary (median, max)", "value": f"{ratio.median():.2f}, {ratio.max():.2f}",
     "reading": "near 1: clustering by company changes little"},
    {"check": "terms whose significance (5%) changes with clustered errors", "value": ", ".join(sig_change) or "none",
     "reading": "none: ordinary errors are safe"}])
indep.to_csv(TABLES / "5a_independence.csv", index=False)

# Strata with at least 5 injuries (CMH and Breslow-Day checks)
srows = []
for res, mask in {"vulnerable road user": set1.crash_with == "vulnerable road user", "parking lot": set1.road4 == "parking lot",
                  "ADS contact 2+": set1.ads2 == 1, "partner contact 2+": set1.cp2 == 1, "night": set1.night == 1,
                  "operator present": set1.operator_present == "yes"}.items():
    for strat in ["company2", "partner2", "inc_year"]:
        s = set1.assign(exposed=mask)
        for lv, g in s.groupby(strat):
            for e, h in g.groupby("exposed"):
                srows.append({"result": res, "stratifier": strat, "stratum": lv, "exposed": e, "records": len(h), "injured": int(h.y.sum())})
st = pd.DataFrame(srows)
st["injuries < 5"] = st.injured < 5
st.to_csv(TABLES / "5a_strata_counts.csv", index=False)

# Q-Q plots
fig, axes = plt.subplots(3, 3, figsize=(12, 11))
def qq(ax, v, color, label):
    (osm, osr), (slope, intercept, _) = stats.probplot(v.dropna().astype(float), dist="norm")
    ax.plot(osm, osr, ".", ms=3, color=color, label=label, alpha=0.6)
    ax.plot(osm, slope * osm + intercept, "-", lw=0.8, color=color)
for ax, (title, col, tf) in zip(axes[0], [("Model year (raw)", "model_year", None), ("Speed (raw)", "speed_mph", None),
                                          ("Speed, log(1 + mph)", "speed_mph", np.log1p)]):
    for lab, c, g in (("not injured", BLUE, set1[set1.y == 0]), ("injured", ORANGE, set1[set1.y == 1])):
        v = g[col] if tf is None else tf(g[col])
        qq(ax, v, c, lab)
    ax.set_title(title); ax.set_xlabel("normal quantiles"); ax.set_ylabel("observed"); ax.legend(fontsize=8.5)
for ax, (title, r) in zip(axes[1], [("ANOVA residuals: moving speed (raw)", resid), ("ANOVA residuals: log moving speed", lresid)]):
    qq(ax, r, BLUE, "residuals"); ax.set_title(title); ax.set_xlabel("normal quantiles"); ax.set_ylabel("residual")
axes[1][2].axis("off")  # Yeo-Johnson on model year overflows, no panel
qq(axes[2][0], pearson, BLUE, "Pearson residuals"); axes[2][0].set_title("Logistic model: Pearson residuals"); axes[2][0].set_xlabel("normal quantiles")
axes[2][1].plot(pearson.rolling(50).mean(), color=BLUE, lw=1); axes[2][1].axhline(0, color="grey", lw=0.8)
axes[2][1].set_title(f"Residuals in report order (mean of 50; DW = {dw:.2f})"); axes[2][1].set_xlabel("record number"); axes[2][1].set_ylabel("rolling mean")
axes[2][2].axis("off")
fig.suptitle("Q-Q plots and independence check (imputed set 1)")
fig.tight_layout()
fig.savefig(FIG / "5a_qq.png", dpi=150)
plt.close(fig)

pd.set_option("display.width", 220, "display.max_columns", 30, "display.float_format", "{:.3f}".format)
print(exp_tab[["question", "table", "source", "min expected", "share < 5", "empty cells", "test to use"]].to_string(index=False))
print()
print(num_tab[num_tab.source == "imputed set 1"][["question", "variable", "group", "n", "mean", "SD", "skewness", "Shapiro p", "n needed (25 x skew^2)",
                                               "large-sample rule met", "outliers |z|>4", "Levene p", "SD ratio (max/min)"]].to_string(index=False))
print()
print(num_tab[num_tab.source == "imputed set 1"][["variable", "group", "transform", "skew after", "Shapiro p after"]].to_string(index=False))
print(); print(pd.DataFrame(anova_rows).to_string(index=False)); print(); print(pd.DataFrame(block).to_string(index=False))
print(); print(indep.to_string(index=False)); print()
print("strata with fewer than 5 injuries:"); print(st[st["injuries < 5"]].groupby(["result", "stratifier"]).size().to_string())
