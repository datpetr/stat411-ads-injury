"""Step 4d: does MAR or MNAR matter? Pooled logistic regression (Rubin's rules) under each missing-data scenario.

Partner contact areas (MNAR): imputed values shifted by -1 / +1 inside MICE, and the extremes all 0 / all 2.
Unknown injury (MNAR): imputed odds of injury multiplied by k (delta adjustment), and the extremes all yes / all no.
MAR: the 28 imputed injuries are left out of the model (multiple imputation, then deletion).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "step4_imputation"
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10,
                     "axes.titlesize": 11, "figure.titlesize": 12})
TERMS = {"partner: heavy vehicle": "Heavy vehicle (vs light)", "partner: fixed object/animal": "Fixed object/animal",
         "partner: vulnerable road user": "Vulnerable road user", "partner: other/unknown": "Other/unknown partner",
         "road: intersection": "Intersection (vs street)", "road: parking lot": "Parking lot",
         "road: other": "Other road", "operator": "Operator present", "company: zoox": "Zoox (vs Waymo)",
         "company: other": "Other company", "old_vehicle": "Model year 2023 or older",
         "night": "Night (21-2 h)", "ads2": "ADS contact 2+", "cp2": "Partner contact 2+"}


def design(d: pd.DataFrame) -> pd.DataFrame:
    """Analysis model predictors (chosen in the EDA)."""
    X = pd.DataFrame(index=d.index)
    for lv in ["heavy vehicle", "fixed object/animal", "vulnerable road user", "other/unknown"]:
        X[f"partner: {lv}"] = (d.crash_with == lv).astype(float)
    road = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]), "other")
    for lv in ["intersection", "parking lot", "other"]:
        X[f"road: {lv}"] = (road == lv).astype(float)
    X["operator"] = (d.operator_present == "yes").astype(float)
    X["company: zoox"] = (d.reporting_entity == "zoox, inc.").astype(float)
    X["company: other"] = (~d.reporting_entity.isin(["waymo llc", "zoox, inc."])).astype(float)
    X["old_vehicle"] = (d.model_year.astype(float) <= 2023).astype(float)
    h = d.hour.astype(float)
    X["night"] = ((h >= 21) | (h <= 2)).astype(float)
    X["ads2"] = (d.n_sv_contact.astype(float) >= 2).astype(float)
    X["cp2"] = (d.n_cp_contact.astype(float) >= 2).astype(float)
    return sm.add_constant(X)


def fit(d: pd.DataFrame):
    """Logistic fit; returns coefficients and their variances."""
    res = sm.Logit((d.injury == "yes").astype(float), design(d)).fit(disp=0)
    return res.params, res.bse ** 2


def rubin(fits: list) -> pd.DataFrame:
    """Rubin's rules: pooled estimate, total variance, t-based 95% interval (Barnard-Rubin df not needed at m=20)."""
    q = pd.DataFrame([f[0] for f in fits])
    u = pd.DataFrame([f[1] for f in fits])
    m = len(fits)
    qbar, ubar, b = q.mean(), u.mean(), q.var(ddof=1) if m > 1 else q.mean() * 0
    t = ubar + (1 + 1 / m) * b
    df = (m - 1) * (1 + ubar / ((1 + 1 / m) * b)) ** 2 if m > 1 else pd.Series(np.inf, index=qbar.index)
    crit = stats.t.ppf(0.975, df)
    p = 2 * stats.t.sf(np.abs(qbar / np.sqrt(t)), df)
    return pd.DataFrame({"OR": np.exp(qbar), "lo": np.exp(qbar - crit * np.sqrt(t)),
                         "hi": np.exp(qbar + crit * np.sqrt(t)), "p": p, "fmi": ((1 + 1 / m) * b / t).fillna(0)})


gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
sets = {n: pd.read_csv(DATA / f"mice_{n}_current.csv", keep_default_na=False, na_values=[""])
        for n in ["mar", "cp_minus1", "cp_plus1"]}
cp_missing = gaps.n_cp_contact.isna().to_numpy()
rng = np.random.default_rng(411)
scen, rate = {}, {}


def run(name: str, frames: list):
    scen[name] = rubin([fit(f) for f in frames])
    rate[name] = np.mean([(f.injury == "yes").mean() for f in frames])


# Complete cases (no imputation) and MAR
run("complete cases (no imputation)", [gaps.dropna()])
mar = [g.reset_index(drop=True) for _, g in sets["mar"].groupby("imp")]
run("MAR (imputed injuries left out)", [f[~f.injury_imputed] for f in mar])
run("MAR, imputed injuries kept", mar)

# Partner contact areas not at random
run("partner contact: imputed -1", [g[~g.injury_imputed] for _, g in sets["cp_minus1"].groupby("imp")])
run("partner contact: imputed +1", [g[~g.injury_imputed] for _, g in sets["cp_plus1"].groupby("imp")])
for v in (0, 2):
    frames = []
    for f in mar:
        f = f.copy()
        f.loc[cp_missing & (f.crash_with != "fixed object/animal").to_numpy(), "n_cp_contact"] = v
        frames.append(f[~f.injury_imputed])
    run(f"partner contact: all missing = {v}", frames)

# Unknown injury not at random: odds of injury multiplied by k
for k in (0.5, 2, 4, 10):
    frames = []
    for f in mar:
        f = f.copy()
        m = f.injury_imputed.to_numpy()
        odds = f.loc[m, "p_injury"] / (1 - f.loc[m, "p_injury"]) * k
        f.loc[m, "injury"] = np.where(rng.random(m.sum()) < odds / (1 + odds), "yes", "no")
        frames.append(f)
    run(f"unknown injury: odds x {k}", frames)
for v in ("yes", "no"):
    frames = [f.assign(injury=np.where(f.injury_imputed, v, f.injury)) for f in mar]
    run(f"unknown injury: all {v}", frames)

# Table
rows = []
for name, r in scen.items():
    for term, lab in TERMS.items():
        rows.append({"scenario": name, "term": lab, **r.loc[term].round(4).to_dict(), "injury_rate": round(rate[name], 4)})
out = pd.DataFrame(rows)
out.to_csv(TABLES / "4d_sensitivity.csv", index=False)

# Figure: one panel per term, one row per scenario
names = list(scen)
colors = ["black", "#1f77b4", "#aec7e8"] + ["#2ca02c"] * 4 + ["#d62728"] * 6
fig, axes = plt.subplots(2, 7, figsize=(19, 8.5), sharey=True)
for ax, (term, lab) in zip(axes.flat, TERMS.items()):
    for j, n in enumerate(names):
        r = scen[n].loc[term]
        if r.OR < 1e-3:  # no injuries in this group: odds ratio cannot be estimated
            ax.text(0.03, j, "not estimable (0 injuries)", va="center", fontsize=8.5, transform=ax.get_yaxis_transform())
            continue
        ax.errorbar(r.OR, j, xerr=[[r.OR - r.lo], [r.hi - r.OR]], fmt="o", color=colors[j], ms=4, lw=1)
    ax.axvline(1, color="grey", lw=0.8, ls="--")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:g}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_title(lab, fontsize=10)
    ax.set_xlabel("odds ratio")
axes[0, 0].set_yticks(range(len(names)), names)
axes[1, 0].set_yticks(range(len(names)), names)
axes[0, 0].invert_yaxis()
fig.suptitle("Odds ratios of injury under each missing-data scenario (95% intervals, Rubin's rules)\n"
             "black: no imputation; blue: MAR; green: partner contact areas not at random; red: unknown injury not at random")
fig.tight_layout()
fig.savefig(FIG / "4d_sensitivity_forest.png", dpi=150)
plt.close(fig)

wide = out.pivot(index="term", columns="scenario", values="OR")[names].reindex(TERMS.values())
with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.2f}".format):
    print(pd.Series(rate).round(4).to_string(), "\n")
    print(wide.to_string())
    print("\np-values")
    print(out.pivot(index="term", columns="scenario", values="p")[names].reindex(TERMS.values()).to_string())
