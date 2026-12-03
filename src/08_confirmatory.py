"""Step D, part 2: the tests chosen from the assumption checks (07_assumptions.py).

Rules: parametric if its assumptions hold, else resampling, rank tests last; an omnibus test before a
follow-up of several groups; every count test gets an odds ratio and a measure fitting the scale.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()  # known injury status only
k["y"] = (k["injury"] == "yes").astype(int)
results = []
B, RNG = 10_000, np.random.default_rng(411)  # bootstrap resamples and seed
PERM_RNG = np.random.default_rng(411)  # own stream, so the permutation test does not shift the bootstrap
CHI_RNG = np.random.default_rng(411)  # own stream for the resampled chi-square


def strength(v):
    """Cohen's labels for phi and Cramer's V with one degree of freedom in the smaller dimension."""
    return "negligible" if v < 0.1 else "small" if v < 0.3 else "medium" if v < 0.5 else "large"


def odds_ratio(table):
    """Odds ratio with Woolf 95% interval; 0.5 added to every cell only if a cell is 0."""
    cells = table + 0.5 * (table.min() == 0)
    or_ = cells[0, 0] * cells[1, 1] / (cells[0, 1] * cells[1, 0])
    se = np.sqrt((1 / cells).sum())
    return f"OR {or_:.2f} ({np.exp(np.log(or_) - 1.96 * se):.2f} to {np.exp(np.log(or_) + 1.96 * se):.2f})"


def gamma_somers(x, y):
    """Goodman-Kruskal gamma and Somers' d (injury given x) for an ordinal x against injury."""
    t = pd.crosstab(x, y).to_numpy()
    conc = sum(t[i, 1] * t[j, 0] for i in range(len(t)) for j in range(i))  # higher x, injured
    disc = sum(t[i, 0] * t[j, 1] for i in range(len(t)) for j in range(i))
    return (conc - disc) / (conc + disc), stats.somersd(t).statistic


def chi_square_groups(name, data, col, min_expected=5):
    """Omnibus test of several nominal groups: chi-square if Cochran's rule holds, else resampled p-value."""
    t = pd.crosstab(data[col], data["y"])
    chi2, p, dof, expected = stats.chi2_contingency(t, correction=False)
    cochran = expected.min() >= 1 and (expected < min_expected).mean() <= 0.2
    if not cochran:  # resampling: shuffle injury labels, keep the margins
        y, g = data["y"].to_numpy(), data[col].to_numpy()
        sims = [stats.chi2_contingency(pd.crosstab(g, CHI_RNG.permutation(y)), correction=False)[0]
                for _ in range(B)]
        p = (np.sum(np.array(sims) >= chi2) + 1) / (B + 1)
    v = np.sqrt(chi2 / t.to_numpy().sum())
    results.append({"question": name, "test": f"chi-square, df {dof}" + ("" if cochran else ", resampled p"),
                    "statistic": round(chi2, 2), "p": p, "effect": "", "scale": "nominal",
                    "association": f"Cramer's V {v:.2f}", "strength": strength(v),
                    "groups": "; ".join(f"{i}: {r[1]} of {r.sum()}" for i, r in t.iterrows()),
                    "smallest_expected": round(expected.min(), 1)})


def two_groups(name, data, flag, scale="nominal", ordinal=None):
    """Injury share in two groups: chi-square if all expected counts >= 5, else Fisher exact."""
    a, n1 = int(data.loc[flag, "y"].sum()), int(flag.sum())
    c, n0 = int(data.loc[~flag, "y"].sum()), int((~flag).sum())
    table = np.array([[a, n1 - a], [c, n0 - c]])
    chi2, p_chi2, _, expected = stats.chi2_contingency(table, correction=False)
    fisher = expected.min() < 5
    phi = np.sqrt(chi2 / table.sum())
    assoc = f"phi {phi:.2f}"
    if ordinal is not None:  # full ordinal variable (0, 1, 2+) against injury
        g, sd = gamma_somers(ordinal, data["y"])
        assoc += f"; gamma {g:.2f}, Somers' d {sd:.3f} (0, 1, 2+)"
    results.append({"question": name, "test": "Fisher exact" if fisher else "chi-square, df 1",
                    "statistic": np.nan if fisher else round(chi2, 2),
                    "p": stats.fisher_exact(table)[1] if fisher else p_chi2, "effect": odds_ratio(table),
                    "scale": scale, "association": assoc, "strength": strength(phi),
                    "groups": f"{a} of {n1} ({a / n1:.1%}) against {c} of {n0} ({c / n0:.1%})",
                    "smallest_expected": round(expected.min(), 1)})


def welch_t(a, b):
    """Welch t statistic (difference in means over its unequal-variance standard error)."""
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def mean_test(name, data, col, block=None):
    """Main: Welch t (CLT, see 07). Checks: Student t, bootstrap, studentized permutation, blocked model."""
    g1 = data.loc[data["y"] == 1, col].to_numpy(float)
    g0 = data.loc[data["y"] == 0, col].to_numpy(float)
    diff = g1.mean() - g0.mean()
    tt = stats.ttest_ind(g1, g0, equal_var=False)
    ci = tt.confidence_interval()
    boot = (g1[RNG.integers(0, len(g1), (B, len(g1)))].mean(axis=1)
            - g0[RNG.integers(0, len(g0), (B, len(g0)))].mean(axis=1))
    pooled = np.concatenate([g1, g0]).mean()  # null: same mean in both groups
    s1, s0 = g1 - g1.mean() + pooled, g0 - g0.mean() + pooled
    null = (s1[RNG.integers(0, len(s1), (B, len(s1)))].mean(axis=1)
            - s0[RNG.integers(0, len(s0), (B, len(s0)))].mean(axis=1))
    p_boot = (np.sum(np.abs(null) >= abs(diff)) + 1) / (B + 1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    x, n1 = np.concatenate([g1, g0]), len(g1)  # permutation: shuffle labels, Welch t (valid with unequal variances)
    t_obs = welch_t(g1, g0)
    perm = np.array([(welch_t(z[:n1], z[n1:]), z[:n1].mean() - z[n1:].mean())
                     for z in (PERM_RNG.permutation(x) for _ in range(B))])
    p_perm = (np.sum(np.abs(perm[:, 0]) >= abs(t_obs)) + 1) / (B + 1)
    p_plain = (np.sum(np.abs(perm[:, 1]) >= abs(diff)) + 1) / (B + 1)  # raw difference: tests same distribution
    row = {"question": name, "test": f"Welch t, df {tt.df:.0f}", "statistic": round(tt.statistic, 2),
           "p": tt.pvalue, "effect": f"difference {diff:.2f} ({ci.low:.2f} to {ci.high:.2f})", "scale": "numeric",
           "groups": f"mean {g1.mean():.2f} (injury, n = {len(g1)}) against {g0.mean():.2f} (n = {len(g0)}); "
                     f"SD {g1.std(ddof=1):.2f} and {g0.std(ddof=1):.2f}",
           "levene_p": stats.levene(g1, g0, center="median").pvalue,
           "p_student": stats.ttest_ind(g1, g0).pvalue, "p_bootstrap": p_boot,
           "bootstrap_ci": f"{lo:.2f} to {hi:.2f}", "bootstrap_skew": round(stats.skew(boot), 3),  # near 0: CLT holds
           "p_permutation": p_perm, "p_permutation_plain": p_plain}
    if block:  # block factor in a linear model, robust (HC3) errors: less residual variance, adjusts for the block
        dd = data.dropna(subset=[block])
        plain = smf.ols(f"{col} ~ C(y)", dd).fit(cov_type="HC3")
        blk = smf.ols(f"{col} ~ C(y) + C({block})", dd).fit(cov_type="HC3")
        b_lo, b_hi = blk.conf_int().loc["C(y)[T.1]"]
        row.update({"block": block, "block_r2": smf.ols(f"{col} ~ C({block})", dd).fit().rsquared,
                    "resid_sd": np.sqrt(plain.mse_resid), "resid_sd_blocked": np.sqrt(blk.mse_resid),
                    "diff_blocked": f"{blk.params['C(y)[T.1]']:.2f} ({b_lo:.2f} to {b_hi:.2f})",
                    "p_blocked": blk.pvalues["C(y)[T.1]"]})
    results.append(row)


cars = k[k["crash_with"] == "Light vehicle"]
road = k[k["roadway_type"].notna()].copy()
ROAD_GROUPS = {"Parking Lot": "Parking", "Parking Garage": "Parking", "Street": "Street/other",
               "Traffic Circle": "Street/other", "Unpaved Road": "Street/other"}  # fixed by meaning before testing
road["road_group"] = road["roadway_type"].replace(ROAD_GROUPS)
band = lambda s: s.clip(upper=2)  # contact areas as an ordinal 0, 1, 2+

# 1-2. Crash partner: omnibus over 5 groups, then the planned follow-up
chi_square_groups("injury share differs between the 5 crash partner groups", k, "crash_with")
two_groups("vulnerable road user against other partners", k, k["crash_with"] == "Vulnerable road user")
# 3-4. Road type: omnibus over 4 road groups, then the follow-up
chi_square_groups("injury share differs between the 4 road groups", road, "road_group")
two_groups("parking (lot or garage) against other roads", road, road["road_group"] == "Parking")
# 5-8. Contact areas (ordinal): 2+ against 0-1, with gamma over 0, 1, 2+
two_groups("2+ ADS contact areas against 0-1, all records", k, k["n_sv_contact"] >= 2,
           "ordinal", band(k["n_sv_contact"]))
two_groups("2+ ADS contact areas against 0-1, light-vehicle partner only", cars, cars["n_sv_contact"] >= 2,
           "ordinal", band(cars["n_sv_contact"]))
two_groups("2+ partner contact areas against 0-1, all records", k, k["n_cp_contact"] >= 2,
           "ordinal", band(k["n_cp_contact"]))
two_groups("2+ partner contact areas against 0-1, light-vehicle partner only", cars, cars["n_cp_contact"] >= 2,
           "ordinal", band(cars["n_cp_contact"]))
# 9. Speed zero against moving
two_groups("speed 0 against moving", k, k["speed_mph"] == 0)
# 10-12. Numeric variables: data not normal, but the large-sample rule is met, so Welch t on the means
mean_test("model year, injury against no injury", k, "model_year", block="reporting_entity")
mean_test("hour, injury against no injury", k, "hour")
mean_test("speed of moving records, injury against no injury", k[k["speed_mph"] > 0], "speed_mph",
          block="roadway_type")

# Sensitivity check, not in the Holm family: the 7 original road types (resampled p, Cochran not met)
n_main = len(results)
chi_square_groups("sensitivity: injury share differs between the 7 original road types", road, "roadway_type")

# Holm correction over the 12 main tests
res = pd.DataFrame(results)
res["role"] = ["main"] * n_main + ["check"] * (len(res) - n_main)
main = res["role"] == "main"
res.loc[main, "p_holm"] = multipletests(res.loc[main, "p"], method="holm")[1]
res["significant_holm_0.05"] = res["p_holm"] < 0.05
res.to_csv(TABLES / "08_tests.csv", index=False)
pd.set_option("display.width", 260)
pd.set_option("display.max_colwidth", 70)
show = res.assign(p=res["p"].map("{:.2g}".format), p_holm=res["p_holm"].map("{:.2g}".format))  # nan for checks
print(show[["question", "test", "statistic", "p", "p_holm", "effect", "association", "strength"]].to_string(index=False))
num = res[res["scale"] == "numeric"]
print("\nnumeric checks:")
print(num[["question", "levene_p", "p_student", "p_bootstrap", "bootstrap_skew", "p_permutation", "block",
           "block_r2", "resid_sd", "resid_sd_blocked", "diff_blocked", "p_blocked"]].round(4).to_string(index=False))
print("\ngroups:")
for q, g in zip(res["question"], res["groups"]):
    print(f"- {q}: {g}")
