"""Step B, part 1: tidiness checks on the current clean table (duplicates, inconsistencies)."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data" / "processed" / "sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
raw = pd.read_csv(ROOT / "data" / "raw" / "SGO-2021-01_Incident_Reports_ADS_current.csv",
                  dtype=str, keep_default_na=False).apply(lambda s: s.str.strip())
raw = raw.assign(_v=raw["Report Version"].astype(int)).sort_values("_v", kind="stable")  # last row = latest version

checks, flagged = [], []


def check(name, mask, note=""):
    """Record how many rows a check flags; keep their report IDs."""
    mask = mask.fillna(False)
    checks.append({"check": name, "rows_flagged": int(mask.sum()), "note": note})
    flagged.extend({"check": name, "report_id": r} for r in d.loc[mask, "report_id"])
    print(f"{name:<58}{int(mask.sum()):>6}")


# 1. Duplicates
check("repeated report ID", d.duplicated("report_id", keep=False))
cols = [c for c in d.columns if c != "report_id"]
check("identical rows apart from report ID", d.duplicated(cols, keep=False),
      "may be legitimate: separate vehicles with the same answers")
r = raw.drop_duplicates("Report ID", keep="last").set_index("Report ID")
r = r.loc[d["report_id"]]
same_crash = ["Incident Date", "Incident Time (24:00)", "City"]
usable = r[same_crash].ne("").all(axis=1).to_numpy()
group = r[same_crash].apply(lambda s: s.str.lower()).agg("|".join, axis=1)
near = pd.Series(group.duplicated(keep=False).to_numpy() & usable, index=d.index)
check("same month, time and city as another row", near,
      "possible second vehicle in one crash; kept as separate records")

# 2. Labels written in different ways
for col in ["crash_with", "roadway_type", "sv_movement", "weather", "operator_present",
            "within_odd", "reporting_entity"]:
    levels = d[col].dropna().unique()
    key = pd.Series(levels).str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
    clash = key.duplicated(keep=False).sum()
    checks.append({"check": f"labels differing only in case or punctuation: {col}",
                   "rows_flagged": int(clash), "note": f"{len(levels)} distinct labels"})
    print(f"{'label variants: ' + col:<58}{int(clash):>6}")

# 3. Impossible or contradictory values
check("hour outside 0-23", ~d["hour"].between(0, 23))
check("month outside 1-12", ~d["inc_month"].between(1, 12))
check("negative or over 100 mph speed", ~d["speed_mph"].between(0, 100))
check("model year after the year following the crash", d["model_year"] > d["inc_year"] + 1)
check("movement 'stopped' or 'parked' with speed above 0",
      d["sv_movement"].isin(["stopped", "parked"]) & (d["speed_mph"] > 0),
      "speed and movement disagree")
check("movement 'proceeding straight' with speed 0",
      d["sv_movement"].eq("proceeding straight") & (d["speed_mph"] == 0),
      "speed and movement disagree")

# 4. Same vehicle, different model year
veh = raw.drop_duplicates("Report ID", keep="last").set_index("Report ID").loc[d["report_id"]]
veh = veh.assign(model_year=d["model_year"].to_numpy())
veh = veh[veh["Same Vehicle ID"].ne("")]
varies = veh.groupby("Same Vehicle ID")["model_year"].transform("nunique") > 1
checks.append({"check": "vehicle ID with more than one model year",
               "rows_flagged": int(varies.sum()), "note": ""})
print(f"{'vehicle ID with more than one model year':<58}{int(varies.sum()):>6}")

pd.DataFrame(checks).to_csv(TABLES / "02_tidy_checks.csv", index=False)
pd.DataFrame(flagged).to_csv(TABLES / "02_flagged_rows.csv", index=False)

print("\nrows 'stopped' with speed above 0, by speed:")
print(d.loc[d["sv_movement"].eq("stopped") & (d["speed_mph"] > 0), "speed_mph"]
      .value_counts().sort_index().to_string())
print("\nspeed: share of zero", round((d["speed_mph"] == 0).mean(), 3),
      "| 99th percentile", d["speed_mph"].quantile(0.99), "| max", d["speed_mph"].max())
