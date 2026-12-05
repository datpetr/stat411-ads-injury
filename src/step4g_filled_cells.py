"""Step 4g: every empty cell and what MICE put in it (set 1, and the spread over the 20 sets)."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
PRED = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present",
        "speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]

gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
mice = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
M = mice.imp.nunique()

rows = []
for c in PRED:
    ids = gaps.loc[gaps[c].isna(), "report_id"]
    vals = mice[mice.report_id.isin(ids)].pivot(index="report_id", columns="imp", values=c).reindex(ids)
    for rid, v in vals.iterrows():
        row = {"report_id": rid, "variable": c, "set 1": v[1]}
        if c in NUMS:
            v = v.astype(float)
            row.update({"most common over sets": v.mode()[0], "agreement": (v == v.mode()[0]).mean(),
                        "median": v.median(), "min": v.min(), "max": v.max()})
        else:
            top = v.value_counts()
            row.update({"most common over sets": top.index[0], "agreement": top.iloc[0] / M})
        rows.append(row)
cells = pd.DataFrame(rows)
cells.to_csv(TABLES / "4g_filled_cells.csv", index=False)

# per variable: how many cells, how often the 20 sets agree
summary = cells.groupby("variable", sort=False).agg(filled=("report_id", "size"),
                                                    mean_agreement=("agreement", "mean"),
                                                    cells_all_sets_agree=("agreement", lambda a: (a == 1).sum()))
summary["mean_agreement"] = summary.mean_agreement.round(3)
summary.to_csv(TABLES / "4g_filled_summary.csv")

per_record = gaps[PRED].isna().sum(axis=1).value_counts().sort_index().rename_axis("empty cells").rename("records")
per_record.to_csv(TABLES / "4g_empty_cells_per_record.csv")
print(summary.to_string(), "\n")
print(per_record.to_string(), "\n", len(cells), "cells")
