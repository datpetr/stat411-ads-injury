"""Step 4e: final imputed table from MICE (MAR) for the later steps.

Tests and pooled models use all 20 imputed sets (`mice_mar_current.csv`).
Steps that need one table (features, prediction models) use imputed set 1, written here.
The 28 unknown injuries stay missing (multiple imputation, then deletion).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
PRED = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present",
        "speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]

gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
mice = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
one = mice[mice.imp == 1].set_index("report_id").reindex(gaps.report_id)

out = gaps.copy()
for c in PRED:
    miss = out[c].isna().to_numpy()
    out.loc[miss, c] = one[c].to_numpy()[miss]
    out[f"{c}_imputed"] = miss  # flag: value filled by MICE
for c in ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]:
    out[c] = out[c].astype(float).round().astype(int)

assert out[PRED].notna().all().all() and out.injury.isna().sum() == 28
out.to_csv(DATA / "sgo_ads_imputed_current.csv", index=False)
print(out.shape, "| filled cells:", int(out.filter(like="_imputed").sum().sum()), "| unknown injury:", out.injury.isna().sum())
