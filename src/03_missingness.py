"""Step B, part 2: where values are missing and why (before any imputation)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from missing_data import little_mcar_test

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data" / "processed" / "sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
raw = pd.read_csv(ROOT / "data" / "raw" / "SGO-2021-01_Incident_Reports_ADS_current.csv",
                  dtype=str, keep_default_na=False).apply(lambda s: s.str.strip())
raw = raw.assign(_v=raw["Report Version"].astype(int)).sort_values("_v")
raw = raw.drop_duplicates("Report ID", keep="last").set_index("Report ID").loc[d["report_id"]]

PRED = ["crash_with", "roadway_type", "sv_movement", "weather", "operator_present", "within_odd",
        "speed_mph", "model_year", "hour", "inc_month", "n_sv_contact", "n_cp_contact"]

# 1. Missingness table and patterns
table = pd.DataFrame({"missing": d[PRED + ["injury"]].isna().sum()})
table["percent"] = (100 * table["missing"] / len(d)).round(2)
print(table.to_string())
table.to_csv(TABLES / "03_missingness_table.csv", index_label="variable")
miss = d[PRED].isna()
print("\nrows with any missing predictor:", int(miss.any(axis=1).sum()),
      "| rows with two or more:", int((miss.sum(axis=1) > 1).sum()),
      "| missing predictor cells:", int(miss.sum().sum()), "of", miss.size)
print("rows with missing injury and a missing predictor:",
      int((d["injury"].isna() & miss.any(axis=1)).sum()))

# 2. Is the hidden Within-ODD value a company confidentiality claim?
cbi = raw["Within ODD? - CBI"].eq("Y").to_numpy()
print("\nmissing within_odd:", int(d["within_odd"].isna().sum()),
      "| CBI claim on Within ODD:", int(cbi.sum()),
      "| both:", int((d["within_odd"].isna().to_numpy() & cbi).sum()))

# Missing partner contact areas by crash partner (only "Unknown" ticked)
print("\nmissing n_cp_contact by crash partner:")
print(d.groupby("crash_with")["n_cp_contact"].agg(records="size", missing=lambda s: s.isna().sum()).to_string())

# 3. Does missingness depend on the reporting company? (permutation test)
rng = np.random.default_rng(SEED)
entity = pd.factorize(d["reporting_entity"])[0]


def entity_chi2(flag):
    n = np.bincount(entity)
    m = np.bincount(entity, weights=flag)
    p = flag.mean()
    return float((((m - n * p) ** 2) / (n * p * (1 - p))).sum())


def permutation_p(flag, reps=10_000):
    flag = flag.astype(float)
    obs = entity_chi2(flag)
    hits = sum(entity_chi2(rng.permutation(flag)) >= obs for _ in range(reps))
    return obs, (hits + 1) / (reps + 1)


rows = []
for var in ["within_odd", "n_cp_contact", "injury"]:
    flag = d[var].isna().to_numpy()
    stat, p = permutation_p(flag)
    by = (d.assign(flag=flag).groupby("reporting_entity")["flag"].agg(["size", "sum"])
          .rename(columns={"size": "records", "sum": "missing"}))
    by["percent"] = (100 * by["missing"] / by["records"]).round(1)
    by.sort_values("missing", ascending=False).to_csv(TABLES / f"03_missing_{var}_by_company.csv")
    print(f"\n{var}: companies with missing values")
    print(by[by["missing"] > 0].sort_values("missing", ascending=False).to_string())
    print(f"permutation test, missing against company: chi-square {stat:.1f}, p = {p:.4f}")
    v = (stat / len(d)) ** 0.5  # Cramer's V for a 2 x k table
    print(f"Cramer's V = {v:.3f}")
    rows.append({"variable": var, "test": "permutation chi-square, company", "statistic": round(stat, 1),
                 "p_value": round(p, 4), "cramers_v": round(v, 3),
                 "note": f"{int(flag.sum())} missing, {SEED=}, 10,000 permutations"})

# 4. Does a missing injury depend on other variables? (logistic regression)
x = pd.DataFrame({
    "Zoox": d["reporting_entity"].eq("zoox, inc.").astype(int),
    "other_company": (~d["reporting_entity"].isin(["waymo llc", "zoox, inc."])).astype(int),
    "speed_10mph": d["speed_mph"] / 10,
    "night_or_early": ((d["hour"] < 6) | (d["hour"] >= 20)).astype(int),
    "partner_vulnerable_user": d["crash_with"].eq("vulnerable road user").astype(int),
    "no_operator": d["operator_present"].eq("no").astype(int),
})
fit = sm.Logit(d["injury"].isna().astype(int), sm.add_constant(x)).fit(disp=0)
ci = np.exp(fit.conf_int())
out = pd.DataFrame({"odds_ratio": np.exp(fit.params), "ci_low": ci[0], "ci_high": ci[1],
                    "p_value": fit.pvalues}).round(3).drop(index="const")
print("\nlogistic regression of 'injury is missing' (28 events):")
print(out.to_string())
out.to_csv(TABLES / "03_missing_injury_logit.csv", index_label="term")

# 5. Little's MCAR test (numeric columns)
numeric = d[["speed_mph", "model_year", "hour", "inc_month", "n_sv_contact", "n_cp_contact"]].astype(float)
numeric["within_odd"] = d["within_odd"].map({"yes": 1.0, "no": 0.0})
chi2_value, dof, p_value, n_patterns = little_mcar_test(numeric)
print(f"\nLittle's MCAR test: chi-square = {chi2_value:.1f}, df = {dof}, p = {p_value:.2e}, "
      f"{n_patterns} patterns")
rows.append({"variable": "6 numeric variables and within_odd (1 = yes)", "test": "Little's MCAR",
             "statistic": round(chi2_value, 1), "p_value": p_value, "cramers_v": "",
             "note": f"df = {dof}, {n_patterns} patterns"})

pd.DataFrame(rows).to_csv(TABLES / "03_missing_tests.csv", index=False)

# 6. Figure: missing share by company
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
fig, axes = plt.subplots(3, 1, figsize=(3.4, 6.4))
for ax, var, title in zip(axes, ["within_odd", "n_cp_contact", "injury"],
                          ["(a) Within-ODD value missing", "(b) Partner contact areas unknown",
                           "(c) Injury status unknown"]):
    by = (d.assign(flag=d[var].isna()).groupby("reporting_entity")["flag"].agg(["size", "mean"]))
    by = by[by["mean"] > 0].sort_values("mean")
    ax.barh([f"{name} ({n})" for name, n in zip(by.index, by["size"])], 100 * by["mean"],
            color="#4C78A8")
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("Records with a missing value (%)", fontsize=8)
    ax.tick_params(labelsize=7)
fig.tight_layout()
fig.savefig(FIG / "03_missing_by_company.pdf")
fig.savefig(FIG / "03_missing_by_company.png", dpi=300)
