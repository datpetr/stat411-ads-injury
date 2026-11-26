"""Compare the current and archive files. Build both tables first."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
TABLES = ROOT / "reports" / "comparison"
FILES = {
    "current": "SGO-2021-01_Incident_Reports_ADS_current.csv",
    "archive": "SGO-2021-01_Incident_Reports_ADS_archive_2021_2025.csv",
}

raw = {k: pd.read_csv(RAW / f, dtype=str, keep_default_na=False) for k, f in FILES.items()}
clean = pd.concat([pd.read_csv(ROOT / "data" / "processed" / f"sgo_ads_clean_{k}.csv",
                               keep_default_na=False, na_values=[""]) for k in FILES],
                  ignore_index=True)

# Raw rows behind the clean table (latest version of each report)
rows = {}
for name, d in raw.items():
    d = d.assign(_v=d["Report Version"].astype(int)).sort_values("_v", kind="stable")
    d = d.drop_duplicates("Report ID", keep="last")
    rows[name] = d[d["Report ID"].isin(clean.loc[clean["source_file"] == name, "report_id"])]
    assert len(rows[name]) == (clean["source_file"] == name).sum()


def show(title, table):
    print(f"\n=== {title} ===\n{table.to_string()}")


def by_file(series):
    """Counts and percentages side by side."""
    t = pd.DataFrame({k: s.value_counts() for k, s in series.items()}).fillna(0).astype(int)
    for k, s in series.items():
        t[f"{k}_%"] = (100 * t[k] / len(s)).round(1)
    return t.sort_values(["current", "archive"], ascending=False)


# 1. Injury rate by file
known = clean.dropna(subset=["injury"])
outcome = pd.DataFrame({
    "rows": clean.groupby("source_file").size(),
    "injury_missing": clean["injury"].isna().groupby(clean["source_file"]).sum(),
    "modelling_rows": known.groupby("source_file").size(),
    "injury_yes": known["injury"].eq("yes").groupby(known["source_file"]).sum(),
})
outcome["injury_%"] = (100 * outcome["injury_yes"] / outcome["modelling_rows"]).round(1)
show("outcome by file", outcome)
outcome.to_csv(TABLES / "02_outcome_by_file.csv")

# 2. Levels of the shared columns we use
USED = ["Highest Injury Severity Alleged", "Crash With", "Roadway Type",
        "SV Pre-Crash Movement", "Driver / Operator Type", "Within ODD?",
        "Automation System Engaged?"]
levels = []
for col in USED:
    t = by_file({k: d[col] for k, d in rows.items()})
    show(col, t)
    levels.append(t.rename_axis("value").reset_index().assign(column=col))
pd.concat(levels).to_csv(TABLES / "02_shared_column_values.csv", index=False)

# 3. Current-only field related to the ADS filter
show("current: Engagement Status", rows["current"]["Engagement Status"].value_counts())

# 4. Numeric variables and missingness
numeric = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact", "n_weather"]
show("numeric by file", clean.groupby("source_file")[numeric].agg(["mean", "median"]).T.round(2))
missing = clean.drop(columns="source_file").isna().groupby(clean["source_file"]).mean()
show("missing % by file", (100 * missing).T.round(1).query("current > 0 or archive > 0"))
no_cp = clean["n_cp_contact"].eq(0).groupby(clean["source_file"]).mean()
show("% with no crash-partner area marked", (100 * no_cp).round(1))

# 5. Candidate harmonized variables (profiled only)
cur, arc = rows["current"], rows["archive"]


def flag(d, *cols):
    return d[list(cols)].eq("Y").any(axis=1)


adverse = ["Weather - Rain", "Weather - Snow", "Weather - Severe Wind"]
candidates = {
    "adverse_weather": {
        "current": flag(cur, *adverse, "Weather - Fog/Smoke/Haze"),
        "archive": flag(arc, *adverse, "Weather - Fog/Smoke"),
    },
    "wet_road": {
        "current": flag(cur, "Roadway-Wet Surface Condition"),
        "archive": arc["Roadway Surface"].eq("Wet"),
    },
    "work_zone": {
        "current": flag(cur, "Roadway-Work Zone"),
        "archive": arc["Roadway Description"].str.contains("Work Zone"),
    },
}
profile = []
for name, pair in candidates.items():
    t = by_file({k: v.map({True: "yes", False: "no"}) for k, v in pair.items()})
    show(name, t)
    profile.append(t.rename_axis("value").reset_index().assign(variable=name))
pd.concat(profile).to_csv(TABLES / "02_candidate_variables.csv", index=False)

# 6. Raw values behind those candidates
for col in ["Weather - Other Text", "Roadway Surface", "Roadway Description"]:
    show(f"archive: {col}", arc[col].str.strip().value_counts().head(15))
show("current: weather flags", pd.Series(
    {c: int(flag(cur, c).sum()) for c in cur if c.startswith("Weather")}))
for col in ["Posted Speed Limit (MPH)", "Lighting"]:
    blank = arc[col].str.strip().isin(["", "Unknown"]).mean()
    print(f"\narchive: {col}: blank or Unknown {blank:.1%}; in current file: {col in cur}")
