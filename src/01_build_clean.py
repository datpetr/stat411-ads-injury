"""Step 1: build the clean table from one raw NHTSA ADS file (default: current)."""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
FILES = {
    "current": "SGO-2021-01_Incident_Reports_ADS_current.csv",
    "archive": "SGO-2021-01_Incident_Reports_ADS_archive_2021_2025.csv",  # kept for later
}
REDACTED = "[REDACTED"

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
WEATHER = ["Clear", "Snow", "Cloudy", "Rain", "Severe Wind"]  # in both files


def log(step, got):
    print(f"{step:<45}{got:>7,}")
    counts.append({"step": step, "rows": got})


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


parser = argparse.ArgumentParser()
parser.add_argument("--source", choices=FILES, default="current")
source = parser.parse_args().source

counts = []
x = pd.read_csv(RAW / FILES[source], dtype=str, keep_default_na=False)
x["source_file"] = source
print(f"source: {source}")
log("1. raw rows", len(x))

x["_version"] = x["Report Version"].astype(int)
x["_submitted"] = pd.to_datetime(x["Report Submission Date"], format="%b-%Y")
dropped = []  # cleaning log: every removed row and why


def drop_log(before, after, reason):
    gone = before.loc[~before.index.isin(after.index)]
    dropped.append(pd.DataFrame({"report_id": gone["Report ID"], "version": gone["_version"],
                                 "action": "drop_row", "reason": reason}))


x = x.sort_values(["_version", "_submitted", "Report ID"], kind="stable")
before = x
x = x.drop_duplicates("Report ID", keep="last")
drop_log(before, x, "older version of the same report")
log("2. latest version per Report ID", len(x))

before = x
x = x[x["Automation System Engaged?"] == "ADS"]
drop_log(before, x, "automation system engaged is not ADS")
log("3. ADS engaged", len(x))

# Month-only dates: break ties by version, then Report ID
key = ["Same Incident ID", "Same Vehicle ID"]
x = x.sort_values(["_submitted", "_version", "Report ID"], kind="stable")
blank = x[key].apply(lambda s: s.str.strip().eq("")).all(axis=1)
log("   rows with blank incident and vehicle ID", int(blank.sum()))
before = x
x = x[blank | ~x.duplicated(key, keep="last")].sort_values("Report ID")  # keep blank-ID rows
drop_log(before, x, "same incident ID and vehicle ID as a later report")
log("4. one row per incident and vehicle", len(x))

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
log("rows with missing injury", int(clean["injury"].isna().sum()))
log("modelling rows", len(modelling))
log("injury = yes", int(modelling["injury"].eq("yes").sum()))
print(f"injury rate: {modelling['injury'].eq('yes').mean():.1%}")
print("incident months:", incident_date.min().strftime("%b %Y"), "to",
      incident_date.max().strftime("%b %Y"))

missing = clean.isna().sum()
print("\nMissing values per column:\n" + missing[missing > 0].to_string())

OUT.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)
clean.to_csv(OUT / f"sgo_ads_clean_{source}.csv", index=False)
# CV groups; a blank incident ID gets its own group
incident_id = x["Same Incident ID"].str.strip()
incident_id = incident_id.mask(incident_id.eq(""), "blank_" + x["Report ID"])
pd.DataFrame({"report_id": x["Report ID"], "same_incident_id": incident_id}).to_csv(
    OUT / f"incident_groups_{source}.csv", index=False)
pd.concat(dropped).sort_values(["report_id", "version"]).to_csv(
    OUT / f"cleaning_log_{source}.csv", index=False)
pd.DataFrame(counts).to_csv(TABLES / f"01_row_counts_{source}.csv", index=False)
missing.rename("n_missing").to_csv(TABLES / f"01_missing_counts_{source}.csv", index_label="column")

# Category levels
for col in ["crash_with", "roadway_type", "sv_movement", "operator_type", "within_odd"]:
    print(f"\n{col}\n" + clean[col].value_counts(dropna=False).to_string())
print("\nincidents with more than one row:", int((incident_id.value_counts() > 1).sum()))
