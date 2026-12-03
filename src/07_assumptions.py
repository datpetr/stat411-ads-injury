"""Step D, part 1: check the assumptions of the planned tests. No hypothesis is tested here."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()  # known injury status only
k["y"] = (k["injury"] == "yes").astype(int)
rows = []

# 0. Independence: one record per vehicle and crash
groups = pd.read_csv(ROOT / "data/processed/incident_groups_current.csv")
repeated = int((groups["same_incident_id"].value_counts() > 1).sum())
rows.append({"comparison": "all tests", "assumption": "independent records (one per vehicle and crash)",
             "result": f"{repeated} incident IDs with more than one record", "met": repeated == 0,
             "consequence": "tests may treat records as independent"})

# 1. Tables against injury: expected counts
TABLES_TO_CHECK = {
    "crash partner (5 groups)": k["crash_with"],
    "vulnerable road user vs other partners": k["crash_with"].eq("Vulnerable road user"),
    "road type (7 original levels)": k["roadway_type"],
    "road type (4 groups)": k["roadway_type"].replace({"Parking Lot": "Parking", "Parking Garage": "Parking",
                                                       "Street": "Street/other", "Traffic Circle": "Street/other",
                                                       "Unpaved Road": "Street/other"}),
    "parking (lot or garage) vs other roads":
        k["roadway_type"].isin(["Parking Lot", "Parking Garage"]).where(k["roadway_type"].notna()),
    "2+ ADS contact areas vs 0-1, light vehicles": k["n_sv_contact"].ge(2).where(k["crash_with"] == "Light vehicle"),
    "2+ partner contact areas vs 0-1, light vehicles":
        k["n_cp_contact"].ge(2).where(k["crash_with"] == "Light vehicle"),
    "2+ ADS contact areas vs 0-1": k["n_sv_contact"].ge(2),
    "2+ partner contact areas vs 0-1": k["n_cp_contact"].ge(2),
    "speed 0 vs moving": k["speed_mph"].eq(0),
}
for name, x in TABLES_TO_CHECK.items():
    x = x.dropna()
    exp = stats.chi2_contingency(pd.crosstab(x, k.loc[x.index, "y"]), correction=False)[3]
    low = (exp < 5).mean()
    if exp.shape[0] == 2:
        ok = exp.min() >= 5
        rule, test = "all expected counts >= 5", "chi-square" if ok else "Fisher exact"
    else:
        ok = exp.min() >= 1 and low <= 0.2
        rule, test = "Cochran: none < 1 and at most 20% < 5", "chi-square" if ok else "resampled p-value"
    rows.append({"comparison": name, "assumption": rule,
                 "result": f"smallest expected {exp.min():.1f}; {low:.0%} of cells < 5", "met": bool(ok),
                 "consequence": f"use {test}"})

# 2. Controlling for crash partner: Breslow-Day (same odds ratio in every partner group)
for name, col in [("2+ ADS contact areas, by crash partner", "n_sv_contact"),
                  ("2+ partner contact areas, by crash partner", "n_cp_contact")]:
    tabs, small = [], 0
    for _, g in k.groupby("crash_with"):
        f = g[col] >= 2
        t = np.array([[g.loc[f, "y"].sum(), (1 - g.loc[f, "y"]).sum()],
                      [g.loc[~f, "y"].sum(), (1 - g.loc[~f, "y"]).sum()]], dtype=float)
        if (t.sum(axis=1) > 0).all():
            tabs.append(t)
            small += int(t.min() == 0)
    p_bd = StratifiedTable(tabs).test_equal_odds().pvalue
    rows.append({"comparison": name, "assumption": "same odds ratio in every partner group (Breslow-Day)",
                 "result": f"p = {p_bd:.2f}; {len(tabs)} usable groups, {small} with an empty cell",
                 "met": bool(p_bd > 0.05),
                 "consequence": "pooled Mantel-Haenszel odds ratio is meaningful" if p_bd > 0.05
                 else "report odds ratios by group"})

# 3. Numeric against injury: t-test assumptions
NUMERIC = {"model year": k["model_year"], "hour": k["hour"], "speed, all records": k["speed_mph"],
           "speed, moving records": k["speed_mph"].where(k["speed_mph"] > 0)}
for name, x in NUMERIC.items():
    x = x.dropna()
    g1, g0 = x[k.loc[x.index, "y"] == 1], x[k.loc[x.index, "y"] == 0]
    sw1, sw0 = stats.shapiro(g1).pvalue, stats.shapiro(g0).pvalue
    normal = sw1 > 0.05 and sw0 > 0.05
    rows.append({"comparison": name, "assumption": "normal in each group (Shapiro-Wilk)",
                 "result": f"injury p = {sw1:.1g}, skew {g1.skew():.2f} (n = {len(g1)}); "
                           f"no injury p = {sw0:.1g}, skew {g0.skew():.2f} (n = {len(g0)})",
                 "met": normal, "consequence": "t-test possible" if normal else "check the large-sample rule"})
    need = [25 * g.skew() ** 2 for g in (g1, g0)]  # Cochran's rule: mean near normal if n > 25 skew^2
    big = len(g1) > need[0] and len(g0) > need[1]
    rows.append({"comparison": name, "assumption": "mean near normal by the CLT (n > 25 skew^2 in each group)",
                 "result": f"injury n = {len(g1)}, needs {need[0]:.0f}; no injury n = {len(g0)}, needs {need[1]:.0f}",
                 "met": big, "consequence": "t-test on the means is valid" if big else "resampling test"})
    lev = stats.levene(g1, g0, center="median").pvalue
    rows.append({"comparison": name, "assumption": "equal variances (Levene, median-centred)",
                 "result": f"p = {lev:.2g}; SD {g1.std():.2f} (injury) and {g0.std():.2f}", "met": bool(lev > 0.05),
                 "consequence": "Student or Welch t" if lev > 0.05 else "Welch t (unequal variances)"})

res = pd.DataFrame(rows)
res.to_csv(TABLES / "07_assumptions.csv", index=False)
pd.set_option("display.width", 260)
pd.set_option("display.max_colwidth", 95)
print(res.to_string(index=False))

# Figure: normal Q-Q plots by injury group
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
show = ["model year", "hour", "speed, moving records"]
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2))
for j, name in enumerate(show):
    x = NUMERIC[name].dropna()
    for i, (grp, label, color) in enumerate([(0, "no injury", "#4C78A8"), (1, "injury", "#F58518")]):
        v = x[k.loc[x.index, "y"] == grp]
        q, obs = stats.probplot(v, dist="norm", fit=False)
        ax = axes[i, j]
        ax.scatter(q, obs, s=4, alpha=0.4, color=color)
        line = np.polyfit(np.percentile(q, [25, 75]), np.percentile(obs, [25, 75]), 1)
        ax.plot(q, np.polyval(line, q), color="grey", lw=0.8)
        ax.set_title(f"{name.capitalize()}, {label} (n = {len(v)})", fontsize=7)
        ax.set_xlabel("Normal quantile", fontsize=6.5)
axes[0, 0].set_ylabel("Observed value")
axes[1, 0].set_ylabel("Observed value")
fig.tight_layout()
fig.savefig(FIG / "07_qq.pdf")
fig.savefig(FIG / "07_qq.png", dpi=200)
