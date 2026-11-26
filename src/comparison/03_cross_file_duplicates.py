"""Look for the same crash in both files."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
TABLES = ROOT / "reports" / "comparison"
FILES = {
    "current": "SGO-2021-01_Incident_Reports_ADS_current.csv",
    "archive": "SGO-2021-01_Incident_Reports_ADS_archive_2021_2025.csv",
}

raw = {k: pd.read_csv(RAW / f, dtype=str, keep_default_na=False)
       .apply(lambda s: s.str.strip()).assign(source_file=k) for k, f in FILES.items()}
for d in raw.values():  # city capitalisation differs
    d["City"] = d["City"].str.lower()
shared = [c for c in raw["current"].columns if c in raw["archive"].columns]
every = pd.concat([d[shared] for d in raw.values()], ignore_index=True)

latest = (every.assign(_v=every["Report Version"].astype(int))
          .sort_values(["_v", "Report ID"], kind="stable")
          .drop_duplicates("Report ID", keep="last"))
stages = {"all versions, all rows": every,
          "latest version, all rows": latest,
          "latest version, ADS only": latest[latest["Automation System Engaged?"] == "ADS"]}

# Matching rules; rows with any blank key field are skipped
RULES = {
    "Report ID": ["Report ID"],
    "incident + vehicle ID": ["Same Incident ID", "Same Vehicle ID"],
    "incident ID": ["Same Incident ID"],
    "vehicle ID + month + time": ["Same Vehicle ID", "Incident Date", "Incident Time (24:00)"],
    "company + month + time + city": ["Reporting Entity", "Incident Date",
                                      "Incident Time (24:00)", "City"],
    "month + time + city (any company)": ["Incident Date", "Incident Time (24:00)", "City"],
}


def cross_file(d, key):
    """Rows whose key appears in both files."""
    d = d[d[key].ne("").all(axis=1)]
    files = d.groupby(key)["source_file"].transform("nunique")
    return d[files > 1].sort_values(key + ["source_file"])


results, candidates = [], []
for stage, d in stages.items():
    for rule, key in RULES.items():
        hit = cross_file(d, key)
        results.append({"stage": stage, "rule": rule,
                        "matched_keys": len(hit.drop_duplicates(key)),
                        "rows": len(hit)})
        if stage == "latest version, ADS only" and len(hit):
            candidates.append(hit.assign(rule=rule, match=hit.groupby(key).ngroup()))

results = pd.DataFrame(results)
print(results.to_string(index=False))
results.to_csv(TABLES / "03_cross_file_matches.csv", index=False)

# Near matches: same month and city, times at most 15 minutes apart
def with_minutes(d):
    t = d["Incident Time (24:00)"].str.extract(r"^(\d{1,2}):(\d{2})").astype(float)
    return d.assign(minutes=60 * t[0] + t[1])


ads = with_minutes(stages["latest version, ADS only"])
ads = ads[ads["Incident Date"].ne("") & ads["City"].ne("") & ads["minutes"].notna()]
near = ads[ads["source_file"] == "current"].merge(
    ads[ads["source_file"] == "archive"], on=["Incident Date", "City"],
    suffixes=(" cur", " arc"))
near["gap_min"] = (near["minutes cur"] - near["minutes arc"]).abs()
near = near[near["gap_min"] <= 15].sort_values(["gap_min", "Report ID cur"])
near["same_vehicle"] = near["Same Vehicle ID cur"] == near["Same Vehicle ID arc"]
NEAR = ["Incident Date", "City", "gap_min", "same_vehicle"] + [
    f"{c} {s}" for c in ["Report ID", "Reporting Entity", "Crash With",
                         "SV Pre-Crash Movement", "SV Precrash Speed (MPH)"]
    for s in ["cur", "arc"]]
near[NEAR].to_csv(TABLES / "03_near_matches.csv", index=False)
print(f"\nNear matches: {len(near)}; same vehicle ID: {near['same_vehicle'].sum()}")
print(near[NEAR].T.to_string())

print("\nIncident months by file (ADS, latest):")
months = stages["latest version, ADS only"].assign(
    month=lambda d: pd.to_datetime(d["Incident Date"], format="%b-%Y", errors="coerce"))
print(months.groupby("source_file")["month"].agg(["min", "max"]).to_string())

SHOW = ["rule", "match", "source_file", "Report ID", "Reporting Entity", "Incident Date",
        "Incident Time (24:00)", "City", "Crash With", "SV Pre-Crash Movement",
        "SV Precrash Speed (MPH)", "Highest Injury Severity Alleged",
        "Same Incident ID", "Same Vehicle ID"]
out = pd.concat(candidates)[SHOW] if candidates else pd.DataFrame(columns=SHOW)
out.to_csv(TABLES / "03_cross_file_candidates.csv", index=False)
print("\nCandidates (ADS, latest):")
print(out.drop(columns=["Same Incident ID", "Same Vehicle ID"]).to_string(index=False))
