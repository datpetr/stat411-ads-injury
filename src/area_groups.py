"""Contact areas of the raw file, grouped for the graphs: Front, Side, Rear, Top/Bottom, none ticked."""
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data/raw/SGO-2021-01_Incident_Reports_ADS_current.csv"
AREAS = {"Front": ["Front Left", "Front", "Front Right"], "Side": ["Left", "Right"],
         "Rear": ["Rear Left", "Rear", "Rear Right"], "Top/Bottom": ["Top", "Bottom"]}
PREFIX = {"n_sv_contact": "SV", "n_cp_contact": "CP"}


def latest_raw():
    """Raw file, latest version of each report, indexed by Report ID."""
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    raw = raw.sort_values("Report Version", key=lambda v: v.astype(int), kind="stable")
    raw = raw.drop_duplicates("Report ID", keep="last").set_index("Report ID")
    return raw


def area_groups(d, col):
    """One True/False column per group for the records of d with known areas; a record can be in several."""
    raw = latest_raw()
    p = d.dropna(subset=[col])
    ticks = raw.loc[p["report_id"], [f"{PREFIX[col]} Contact Area - {a}" for g in AREAS.values() for a in g]].eq("Y")
    ticks.index = p.index
    ticks.columns = [a for g in AREAS.values() for a in g]
    assert (ticks.sum(axis=1) == p[col]).all()  # same ticks as the counts of the clean table
    out = pd.DataFrame({name: ticks[g].any(axis=1) for name, g in AREAS.items()})
    out["none ticked"] = p[col] == 0
    return out
