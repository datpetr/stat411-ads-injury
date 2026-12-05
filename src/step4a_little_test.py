"""Step 4a: Little's MCAR test on the analysed data, in several variable sets."""
from pathlib import Path

import pandas as pd
from missing_data import little_mcar_test

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])

NUM = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
X = d[NUM].astype(float)
X["operator_present"] = d["operator_present"].map({"yes": 1.0, "no": 0.0})  # 0/1 codes keep the gaps
X["injury"] = d["injury"].map({"yes": 1.0, "no": 0.0})
for level in ["light vehicle", "heavy vehicle", "fixed object/animal", "vulnerable road user"]:
    X[f"partner: {level}"] = (d["crash_with"] == level).astype(float).where(d["crash_with"].notna())
PARTNER = [c for c in X if c.startswith("partner:")]  # "other/unknown" is the reference

# Whole data set: every categorical predictor as 0/1 columns (rare levels joined, first level = reference)
GROUPS = {"roadway_type": ["street", "intersection", "parking lot"],
          "sv_movement": ["stopped", "proceeding straight", "parked"],
          "reporting_entity": ["waymo llc", "zoox, inc."],
          "weather": ["clear", "cloudy", "partly cloudy"]}
ALL = NUM + ["operator_present", "injury"] + PARTNER
for c, keep in GROUPS.items():
    g = d[c].where(d[c].isin(keep) | d[c].isna(), "other")
    for level in [lv for lv in g.dropna().unique() if lv != keep[0]]:
        X[f"{c}: {level}"] = (g == level).astype(float).where(g.notna())
        ALL.append(f"{c}: {level}")

SETS = {  # name: columns; the whole data set first, then subsets that show which variable drives the result
    "0. whole data set: 11 predictors + injury (categories as 0/1)": ALL,
    "0b. whole data set without partner contact areas": [c for c in ALL if c != "n_cp_contact"],
    "0c. 10 predictors (no partner contact areas, no injury)": [c for c in ALL if c not in ("n_cp_contact", "injury")],
    "0d. 11 predictors, no injury": [c for c in ALL if c != "injury"],
    "A. 5 numeric predictors": NUM,
    "B. as A, without partner contact areas": [c for c in NUM if c != "n_cp_contact"],
    "C. 5 numeric + operator present + injury (0/1)": NUM + ["operator_present", "injury"],
    "D. as C, without partner contact areas": [c for c in NUM if c != "n_cp_contact"] + ["operator_present", "injury"],
    "D1. as B + operator present": [c for c in NUM if c != "n_cp_contact"] + ["operator_present"],
    "D2. as B + injury": [c for c in NUM if c != "n_cp_contact"] + ["injury"],
    "E. partner contact areas + crash partner (0/1 per level)": ["n_cp_contact"] + PARTNER,
    "F. ADS contact areas + crash partner (0/1 per level)": ["n_sv_contact"] + PARTNER,
}
rows = []
for name, cols in SETS.items():
    chi2, dof, p, patterns = little_mcar_test(X[cols])
    rows.append({"variables": name, "chi2": round(chi2, 1), "df": dof, "p_value": p, "patterns": patterns,
                 "decision (5%)": "reject MCAR" if p < 0.05 else "MCAR not rejected"})
out = pd.DataFrame(rows)
out.to_csv(TABLES / "4a_little_test.csv", index=False)
with pd.option_context("display.width", 160, "display.max_colwidth", 60):
    print(out.to_string(index=False))
