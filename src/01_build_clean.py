"""Step 1: rebuild the cleaned modelling table from the two raw NHTSA ADS files."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
FILES = {
    "current": "SGO-2021-01_Incident_Reports_ADS_current.csv",
    "archive": "SGO-2021-01_Incident_Reports_ADS_archive_2021_2025.csv",
}
REDACTED = "[REDACTED"
KEEP_BLANK_ID_ROWS = False

CRASH_WITH = {
    "Light vehicle": ["Passenger Car", "SUV", "Pickup Truck", "Van"],
    "Heavy vehicle": ["Heavy Truck", "Bus"],
    "Vulnerable road user": [
        "Motorcycle", "Non-Motorist: Cyclist", "Non-Motorist: Pedestrian",
        "Non-Motorist: Scooter - Skateboard", "Non-Motorist: Other",
    ],
    "Fixed object/animal": ["Other Fixed Object", "Pole / Tree", "Animal"],
}
CRASH_WITH = {raw: group for group, raws in CRASH_WITH.items() for raw in raws}
SIDES = ["Rear Left", "Left", "Front Left", "Rear", "Top", "Front",
         "Rear Right", "Right", "Front Right", "Bottom"]  # "Unknown" is not counted
WEATHER = ["Clear", "Snow", "Cloudy", "Rain", "Severe Wind"]  # flags shared by both files


def log(step, got, expected=None):
    note = "" if expected is None else f"   (brief: {expected:,}; diff {got - expected:+,})"
    print(f"{step:<45}{got:>7,}{note}")
    counts.append({"step": step, "rows": got, "brief": expected})


def clean_text(s):
    """Blank, 'Unknown' and redacted values become missing."""
    s = s.str.strip()
    return s.mask(s.eq("") | s.eq("Unknown") | s.str.startswith(REDACTED))


def injury_label(s):
    none = ["No Injuries Reported", "No Injured Reported",
            "Property Damage. No Injured Reported"]
    out = pd.Series(pd.NA, index=s.index, dtype="object")
    out[s.isin(none)] = "no"
    out[s.str.startswith(("Minor", "Moderate", "Serious", "Fatality"))] = "yes"
    unmapped = set(s[out.isna()]) - {"", "Unknown"}
    assert not unmapped, f"unmapped injury labels: {unmapped}"
    return out


counts = []
frames = {k: pd.read_csv(RAW / f, dtype=str, keep_default_na=False) for k, f in FILES.items()}
log("raw rows, current file", len(frames["current"]), 1595)
log("raw rows, archive file", len(frames["archive"]), 2295)
shared = [c for c in frames["current"].columns if c in frames["archive"].columns]
log("shared columns", len(shared), 89)

x = pd.concat([d[shared].assign(source_file=k) for k, d in frames.items()], ignore_index=True)
log("1. stacked rows", len(x), 3890)

x["_version"] = x["Report Version"].astype(int)
x["_submitted"] = pd.to_datetime(x["Report Submission Date"], format="%b-%Y")
x = x.sort_values(["_version", "_submitted", "Report ID"], kind="stable")
x = x.drop_duplicates("Report ID", keep="last")
log("2. latest version per Report ID", len(x), 3450)

x = x[x["Automation System Engaged?"] == "ADS"]
log("3. ADS engaged", len(x), 3411)

# Submission dates have month precision only, so ties are broken by version, then Report ID.
# KEEP_BLANK_ID_ROWS = False follows the brief: blank IDs match each other, which merges
# unrelated reports into one row. True keeps all of them. Student's decision.
key = ["Same Incident ID", "Same Vehicle ID"]
x = x.sort_values(["_submitted", "_version", "Report ID"], kind="stable")
blank = x[key].apply(lambda s: s.str.strip().eq("")).all(axis=1)
log("   rows with blank incident and vehicle ID", int(blank.sum()))
duplicate = x.duplicated(key, keep="last")
if KEEP_BLANK_ID_ROWS:
    duplicate &= ~blank
x = x[~duplicate].sort_values("Report ID")
log("4. one row per incident and vehicle", len(x), 3034)

roadway = clean_text(x["Roadway Type"])
odd = clean_text(x["Within ODD?"])
within_odd = pd.Series(pd.NA, index=x.index, dtype="object")
within_odd[odd.eq("Yes").fillna(False)] = "Yes"
within_odd[odd.isin(["No, see Narrative", "Exiting ODD"])] = "No"

incident_date = pd.to_datetime(x["Incident Date"].replace("", pd.NA), format="%b-%Y")
clean = pd.DataFrame({
    "report_id": x["Report ID"],
    "source_file": x["source_file"],
    "inc_year": incident_date.dt.year.astype("Int64"),
    "reporting_entity": x["Reporting Entity"],
    "injury": injury_label(x["Highest Injury Severity Alleged"]),
    "crash_with": x["Crash With"].map(CRASH_WITH).fillna("Other/unknown"),
    "roadway_type": roadway,
    "sv_movement": clean_text(x["SV Pre-Crash Movement"]),
    "operator_type": clean_text(x["Driver / Operator Type"]),
    "within_odd": within_odd,
    "speed_mph": pd.to_numeric(clean_text(x["SV Precrash Speed (MPH)"])),
    "model_year": pd.to_numeric(clean_text(x["Model Year"])).astype("Int64"),
    "hour": pd.to_numeric(x["Incident Time (24:00)"].str.extract(r"^(\d{1,2}):")[0]).astype("Int64"),
    "inc_month": incident_date.dt.month.astype("Int64"),
    "n_sv_contact": sum(x[f"SV Contact Area - {s}"].eq("Y").astype(int) for s in SIDES),
    "n_cp_contact": sum(x[f"CP Contact Area - {s}"].eq("Y").astype(int) for s in SIDES),
    "n_weather": sum(x[f"Weather - {w}"].eq("Y").astype(int) for w in WEATHER),
})
assert clean.shape[1] == 17 and clean["report_id"].is_unique

modelling = clean.dropna(subset=["injury"])
log("rows with missing injury", int(clean["injury"].isna().sum()), 53)
log("modelling rows", len(modelling), 2981)
log("injury = yes", int(modelling["injury"].eq("yes").sum()), 297)
print(f"injury rate: {modelling['injury'].eq('yes').mean():.1%}   (brief: 10.0%)")

missing = clean.isna().sum()
print("\nMissing values per column:\n" + missing[missing > 0].to_string())

OUT.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)
clean.to_csv(OUT / "sgo_ads_clean_rebuilt.csv", index=False)
# Incident ID is not one of the 17 columns; kept separately for grouped cross-validation.
x[["Report ID", "Same Incident ID"]].rename(
    columns={"Report ID": "report_id", "Same Incident ID": "same_incident_id"}
).to_csv(OUT / "incident_groups.csv", index=False)
pd.DataFrame(counts).astype({"brief": "Int64"}).to_csv(TABLES / "01_row_counts.csv", index=False)
missing.rename("n_missing").to_csv(TABLES / "01_missing_counts.csv", index_label="column")

# Levels, for checking our grouping rules against the student's table
for col in ["crash_with", "roadway_type", "sv_movement", "operator_type", "within_odd",
            "n_weather", "n_sv_contact", "n_cp_contact"]:
    print(f"\n{col}\n" + clean[col].value_counts(dropna=False).to_string())
print("\nn_weather == 0 share by source file:")
print(clean.groupby("source_file")["n_weather"].apply(lambda s: s.eq(0).mean()).round(3).to_string())
groups = x.loc[x["Same Incident ID"] != "", "Same Incident ID"].value_counts()
print("\nincidents with more than one row:", int((groups > 1).sum()))
