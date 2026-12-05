"""Step 2b: create MCAR gaps so each predictor has 7% missing in total (guideline: 5-10%)."""
from pathlib import Path

import numpy as np
import pandas as pd
from eda_tools import chi_square_report
from scipy import stats
from missing_data import little_mcar_test

SEED, SHARE = 411, 0.07
ROOT = Path(__file__).resolve().parents[1]
OUT, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
PRED = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present",
        "speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]  # never: injury, ID, year
num = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]

d = pd.read_csv(OUT / "sgo_ads_clean_current.csv", keep_default_na=False, na_values=[""])
real = d[PRED].isna()

# Top up each column to 7% missing: a lottery among its known cells, whatever their values (MCAR)
rng = np.random.default_rng(SEED)
target = round(SHARE * len(d))
parts = []
for c in PRED:
    known = d.index[~real[c]].to_numpy()
    pick = rng.choice(known, size=max(0, target - int(real[c].sum())), replace=False)
    parts.append(pd.DataFrame({"report_id": d.loc[pick, "report_id"].to_numpy(), "column": c,
                               "true_value": d.loc[pick, c].to_numpy()}))
mask = pd.concat(parts, ignore_index=True)
g = d.copy()
for c, sub in mask.groupby("column"):
    g.loc[g["report_id"].isin(sub["report_id"]), c] = np.nan
created = g[PRED].isna() & ~real

# Shares per column
summary = pd.DataFrame({"real_missing": real.sum(), "created": created.sum(),
                        "total_missing": g[PRED].isna().sum()})
summary["created_pct_of_observed"] = (100 * summary["created"] / (~real).sum()).round(2)
summary["total_pct"] = (100 * summary["total_missing"] / len(g)).round(2)
print(summary.to_string())
print(f"\ncreated {int(created.sum().sum())} of {int((~real).sum().sum())} observed cells "
      f"({100 * created.sum().sum() / (~real).sum().sum():.2f}%); all missing now "
      f"{100 * g[PRED].isna().sum().sum() / g[PRED].size:.2f}% of {g[PRED].size} predictor cells")
print("records with at least one gap:", int(g[PRED].isna().any(axis=1).sum()),
      "| with every predictor missing:", int(g[PRED].isna().all(axis=1).sum()))

# Checks: the created gaps should not depend on injury or on any other variable
checks = []
k = g.dropna(subset=["injury"])
for c in PRED:
    if created[c].sum() < 10:  # too few created gaps to test (partner contact areas: 3)
        continue
    flag = created.loc[k.index, c].astype(int)
    r = chi_square_report(k["injury"], flag, SEED, reps=2000)
    checks.append({"created_gap_in": c, "against": "injury", "test": "chi-square",
                   "p_value": r["p_chi2"], "effect": r["cramers_v"]})
    own = [c] if c not in num else []  # the hidden value itself (MNAR check), categorical
    for other in sorted({"crash_with", "reporting_entity", "operator_present", *own}):
        ok = ~real[other] & ~real[c]  # c could be removed, other is known
        r = chi_square_report(d.loc[ok, other], created.loc[ok, c].astype(int), SEED, reps=2000)
        checks.append({"created_gap_in": c, "against": other + (" (own true value)" if other == c else ""),
                       "test": "chi-square, permutation p", "p_value": r["p_permutation"],
                       "effect": r["cramers_v"]})  # small expected counts (20 companies)
    if c in num:  # own true value, numeric: Welch t-test of removed against kept values
        ok = ~real[c]
        t = stats.ttest_ind(d.loc[ok & created[c], c].astype(float), d.loc[ok & ~created[c], c].astype(float),
                            equal_var=False)
        checks.append({"created_gap_in": c, "against": c + " (own true value)", "test": "Welch t",
                       "p_value": t.pvalue, "effect": t.statistic})
checks = pd.DataFrame(checks)
print("\nchecks (created gap flag against a variable):", len(checks), "tests;",
      int((checks["p_value"] < 0.05).sum()), "with p < 0.05 (about", round(0.05 * len(checks), 1), "expected by chance)")
print("largest Cramer's V:", checks.loc[checks["test"] != "Welch t", "effect"].max().round(3))
print(checks[checks["p_value"] < 0.05].round(4).to_string(index=False))

complete = ~real[num].any(axis=1)  # records without real numeric gaps: only created gaps remain
only_created = d.loc[complete, num].astype(float).mask(created.loc[complete, num])
chi2_value, dof, p_value, n_patterns = little_mcar_test(only_created)
print(f"Little's test, created gaps in the 5 numeric variables: chi-square {chi2_value:.1f}, "
      f"df {dof}, p = {p_value:.3f}")

g.to_csv(OUT / "sgo_ads_gaps_current.csv", index=False)
mask.to_csv(OUT / "missing_mask_current.csv", index=False)
summary.to_csv(TABLES / "02b_gaps_by_column.csv", index_label="column")
checks.round(4).to_csv(TABLES / "02b_mcar_checks.csv", index=False)
pd.DataFrame([{"test": "Little's MCAR, created gaps, 5 numeric", "chi2": round(chi2_value, 2), "df": dof,
               "p_value": round(p_value, 4), "patterns": n_patterns}]).to_csv(TABLES / "02b_little_test.csv", index=False)
