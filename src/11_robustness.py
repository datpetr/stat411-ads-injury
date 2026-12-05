"""Step D, part 5: robustness checks of the test plan, Step 7 (items 7.1, 7.2, 7.4 to 7.7)."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.power import NormalIndPower

from confirm_tests import main_tests, prepare

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv", keep_default_na=False, na_values=[""])
base = main_tests(prepare(d))
pd.set_option("display.width", 240)


def compare(name, res):
    """Main results against a rerun: direction and Holm significance."""
    out = base[["question", "measure", "effect", "p_holm", "significant_holm"]].merge(
        res[["question", "effect", "effect_low", "effect_high", "p_holm", "significant_holm", "n", "injuries"]],
        on="question", suffixes=("_main", "_rerun"))
    ratio = out["measure"].eq("odds ratio")
    centre = np.where(ratio, 1.0, 0.0)  # no effect: odds ratio 1, difference 0
    same_dir = np.sign(out["effect_main"] - centre) == np.sign(out["effect_rerun"] - centre)
    out["same_direction"] = same_dir | out["measure"].eq("Cramer's V")
    out["same_conclusion"] = out["significant_holm_main"] == out["significant_holm_rerun"]
    out.insert(0, "check", name)
    return out


checks = []
# 7.1 Without the 16 speed and movement contradictions
flag = pd.read_csv(TABLES / "02_flagged_rows.csv")
contra = flag.loc[flag["check"].str.startswith("movement"), "report_id"]
checks.append(compare(f"7.1 without {len(contra)} speed/movement contradictions",
                      main_tests(prepare(d[~d["report_id"].isin(contra)]))))

# 7.2 Without the records whose ADS was verified not engaged (latest report version)
raw = pd.read_csv(ROOT / "data/raw/SGO-2021-01_Incident_Reports_ADS_current.csv", dtype=str, keep_default_na=False)
raw["_v"] = raw["Report Version"].astype(int)
status = raw.sort_values("_v").drop_duplicates("Report ID", keep="last").set_index("Report ID")["Engagement Status"]
not_engaged = d["report_id"].map(status).eq("Verified Not Engaged")
checks.append(compare(f"7.2 without {int(not_engaged.sum())} verified not engaged",
                      main_tests(prepare(d[~not_engaged]))))

# 7.4 Unknown injury status: all injuries, then none
for value, label in [(1, "all 28 unknown as injury"), (0, "all 28 unknown as no injury")]:
    checks.append(compare(f"7.4 {label}", main_tests(prepare(d, injury_unknown=value))))

rob = pd.concat(checks, ignore_index=True)
rob.to_csv(TABLES / "11_sensitivity.csv", index=False)
print(rob.groupby("check")[["same_direction", "same_conclusion"]].sum().assign(of=12).to_string())
print(rob.loc[~rob["same_conclusion"] | ~rob["same_direction"]].round(4).to_string(index=False))

# 7.5 Adjusted standardized residuals of the injury cell, omnibus follow-ups
k = prepare(d)
resid = []
for name, data, col in [("crash partner", k, "crash_with"), ("road group", k.dropna(subset=["road_group"]), "road_group")]:
    t = pd.crosstab(data[col], data["y"])
    n, inj = t.sum(axis=1), t[1]
    N, p = n.sum(), inj.sum() / n.sum()
    z = (inj - n * p) / np.sqrt(n * p * (1 - p) * (1 - n / N))
    cut = stats.norm.ppf(1 - 0.05 / len(t) / 2)  # Bonferroni over the groups, two-sided
    for g in t.index:
        resid.append({"omnibus": name, "group": g, "records": int(n[g]), "injuries": int(inj[g]),
                      "rate": inj[g] / n[g], "expected": n[g] * p, "adjusted_residual": z[g], "cutoff": cut,
                      "result": "more than expected" if z[g] > cut else "fewer than expected" if z[g] < -cut
                      else "as expected"})
res5 = pd.DataFrame(resid)
res5.to_csv(TABLES / "11_adjusted_residuals.csv", index=False)
print("\n", res5.round(3).to_string(index=False))


# 7.6 Cochran-Armitage trend test over 0, 1, 2+ contact areas
def armitage(x, y):
    """Cochran-Armitage test for a trend in the injury share over ordered scores."""
    t = pd.crosstab(x, y)
    s, n, r = t.index.to_numpy(float), t.sum(axis=1).to_numpy(), t[1].to_numpy()
    pbar = r.sum() / n.sum()
    stat = (s * (r - n * pbar)).sum()
    var = pbar * (1 - pbar) * ((n * s ** 2).sum() - (n * s).sum() ** 2 / n.sum())
    z = stat / np.sqrt(var)
    return z, 2 * stats.norm.sf(abs(z)), " / ".join(f"{int(a)} of {int(b)}" for a, b in zip(r, n))


cars = k[k["crash_with"] == "light vehicle"]
trend = []
for name, data, col in [("ADS contact areas, all", k, "n_sv_contact"), ("ADS contact areas, light vehicle", cars, "n_sv_contact"),
                        ("partner contact areas, all", k, "n_cp_contact"),
                        ("partner contact areas, light vehicle", cars, "n_cp_contact")]:
    z, p, counts = armitage(data[col].clip(upper=2), data["y"])
    trend.append({"variable": name, "injured of records (0 / 1 / 2+)": counts, "z": z, "p": p})
res6 = pd.DataFrame(trend)
res6.to_csv(TABLES / "11_trend.csv", index=False)
print("\n", res6.round(5).to_string(index=False))

# 7.7 Smallest difference detectable with 80% power, alpha 0.05 two-sided
mult = stats.norm.ppf(0.975) + stats.norm.ppf(0.80)
power = []
for name, data, col in [("model year", k, "model_year"), ("hour", k, "hour"),
                        ("moving speed", k[k["speed_mph"] > 0], "speed_mph")]:
    g1, g0 = data.loc[data["y"] == 1, col], data.loc[data["y"] == 0, col]
    se = np.sqrt(g1.var() / len(g1) + g0.var() / len(g0))
    obs = base.loc[base["question"] == name, "effect"].iloc[0]
    power.append({"test": name, "n_injury": len(g1), "n_no_injury": len(g0), "observed": obs,
                  "detectable_difference": mult * se, "unit": {"model year": "years", "hour": "hours"}.get(name, "mph")})
moving, stopped = k[k["speed_mph"] > 0], k[k["speed_mph"] == 0]
p0 = moving["y"].mean()
h = NormalIndPower().solve_power(nobs1=len(stopped), ratio=len(moving) / len(stopped), alpha=0.05, power=0.8)
odds = lambda q: q / (1 - q)
p_hi, p_lo = np.sin(np.arcsin(np.sqrt(p0)) + h / 2) ** 2, np.sin(np.arcsin(np.sqrt(p0)) - h / 2) ** 2
power.append({"test": "speed 0 vs moving", "n_injury": len(stopped), "n_no_injury": len(moving),
              "observed": base.loc[base["question"] == "speed 0 vs moving", "effect"].iloc[0],
              "detectable_difference": f"OR below {odds(p_lo) / odds(p0):.2f} or above {odds(p_hi) / odds(p0):.2f}",
              "unit": "odds ratio (groups: stopped, moving)"})
res7 = pd.DataFrame(power)
res7.to_csv(TABLES / "11_power.csv", index=False)
print("\n", res7.round(3).to_string(index=False))
