# Column harmonization: archive and current ADS files

Definitions come from the two NHTSA data dictionaries in this folder (current: dated
16 November 2026; archive: latest change log entry 24 July 2025). Counts come from
`src/comparison/02_compare_sources.py`, on 3,238 rows (current 1,744, archive 1,494).
The main analysis now uses the current file only; this note is kept for later.

**Status: proposal.** No column matching below has been applied to the cleaned table.

## 1. Unmatched columns that can be matched

| Topic | Current | Archive | Proposed action |
|---|---|---|---|
| Fog | `Weather - Fog/Smoke/Haze` | `Weather - Fog/Smoke` | Combine inside `adverse_weather`. Current also includes haze |
| Wet road | `Roadway-Wet Surface Condition` (flag) | `Roadway Surface` = Wet (one choice: Dry, Snow/Slush/Ice, Wet, Other, Unknown) | Possible, different formats. 2.2% current, 5.4% archive |
| Work zone | `Roadway-Work Zone` | `Roadway Description` contains Work Zone | Possible, multi-choice against one choice. 1.8%, 1.5% |
| Traffic incident, markings, unusual conditions | `Roadway-Traffic Incident`, `-Missing/Degraded Marking`, `-No Unusual Conditions`, `-Other-See Narrative`, `-Unknown` | other values of `Roadway Description` | Possible, same caveat. Not planned |
| Degraded surface | `Roadway-Degraded Surface` | none listed | Drop |
| Air bags | `Any Air Bags Deployed?` (both vehicles) | `SV ...`, `CP Any Air Bags Deployed?` | Matchable. **Not a predictor**: consequence of the crash |
| Towed | `Was Any Vehicle Towed?` | `SV ...`, `CP Was Vehicle Towed?` | Same: not a predictor |
| Belts | `Were All Passengers Belted?` | `SV Were All Passengers Belted?` | Matchable, different values. Drop: not a crash circumstance for this study |
| Software version | `Automation Feature Version`, `... CBI` | `ADAS/ADS System`, `Hardware`, `Software Version` (with `Unk`, `CBI`) | Drop: company-specific text, often redacted |
| Notice source | `Source - Other - See Narrative`, `- Internal Process Review`, `- NHTSA VOQ`, `- Other Entity`, `- State or Other Agency` | `Source - Other`, `Source - Other Text` | Drop: how the company learned of the crash |

## 2. Current only, no match

| Columns | Action |
|---|---|
| `Engagement Status` | **Decision needed** (section 5) |
| `Weather - Partly Cloudy`, `- Dust Storm`, `- Severe Hurricane`, `- Structure-Indoor`, `- Unk - See Narrative` | Not used by `adverse_weather`. Dust storm (1 row) and hurricane (0 rows) could be added |
| `VIN Decoded`, `Make - Unknown` | Drop: administrative |

## 3. Archive only, no match

| Columns | Action |
|---|---|
| `Posted Speed Limit (MPH)`, `... Unknown`, `Lighting` | Circumstances, almost complete in the archive (blank or Unknown 1.1% and 0.1%), but no current field. Drop from the combined table; could be used in an archive-only sensitivity analysis |
| `Weather - Unknown`, `- Other`, `- Other Text` | Drop. Only 1 kept row has other-weather text (indoor lot) |
| `Property Damage?` | Drop: consequence of the crash |
| `Mileage`, `Mileage - Unknown` | Drop: no current field |
| `VIN - Unknown`, `ADS Equipped?`, `Notice Received Date` | Drop: administrative |
| `Other Reporting Entities?` (3 columns) | Drop |
| Federal exemption (4 columns), state or local permit (2 columns) | Drop |
| `Law Enforcement Investigating?`, `Rep Ent Or Mfr Investigating?`, officer name, phone, email and their `Unknown` flags (8 columns) | Drop: follow-up, partly redacted |

## 4. Shared columns that differ between files

An identical name was not enough.

| Column | Definition difference | Seen in the data | Consequence |
|---|---|---|---|
| `Highest Injury Severity Alleged` | Archive: one grade per severity; Minor = no medical treatment. Current: each grade split by hospitalization; adds a property-damage value | Apart from Fatality and Unknown, no label appears in both raw files | Yes/no mapping covers both. **Do not compare severity grades.** The yes/no boundary may also differ |
| `Within ODD?` | Current adds `Exiting ODD` | `Unknown, see Narrative`: 151 archive, 0 current. Missing: 12.7% archive, 0.9% current | Missingness depends strongly on file. The build script treats "Unknown, see Narrative" as missing |
| `Weather - Clear`, `- Cloudy` | Current adds `Partly Cloudy` | `n_weather` mean 0.99 archive, 0.90 current | Replace `n_weather` with `adverse_weather` |
| `Roadway Type` | Main definitions read the same; only current lists Parking Garage | Intersection 32.0% archive, 19.7% current; Street 57.2%, 68.8% | Cause not known |
| `Driver / Operator Type` | Definitions read the same | None 61.2% archive, 83.9% current; Remote 8.2%, 0.4% | Cause not known. Related to file, so check confounding |
| `Crash With` | Archive list has no Scooter - Skateboard | 6 current rows | No effect: grouped as vulnerable road user |
| `Model Year` | Current may come from VIN decoding; archive is entered by the company | mean 2022.15 archive, 2023.98 current | Newer in the later period; related to file |
| `SV Contact Area` | none noted | mean count 1.27 archive, 1.06 current | Cause not known |
| `Automation System Engaged?` | Archive: highest level engaged in the 30 s before the crash. Current: whether the vehicle was ADAS, ADS or unknown at the time; engagement moved to `Engagement Status` | see section 5 | The step 3 filter does not mean the same thing in both |

### `adverse_weather` (rain, snow, severe wind or fog)

| | Current | Archive |
|---|---|---|
| yes | 64 (3.7%) | 58 (3.9%) |
| no | 1,680 (96.3%) | 1,436 (96.1%) |

Similar shares in both files. This does not prove the two forms measure it identically.

## 5. Decisions for the student

1. **`Engagement Status`.** Among the 1,744 current rows kept as ADS: 1,689 Verified
   Engaged, 2 Alleged Engaged, 2 Unknown, **51 Verified Not Engaged**. After reading the
   51 narratives, the recommendation is to **keep them in the main analysis** and run a
   sensitivity analysis on reviewed manual-driving cases from both files. See
   [engagement and merging review](engagement_and_merging_review.md).
2. **Replace `n_weather` with `adverse_weather`** (yes/no). This makes a sixth categorical
   predictor if counted as categorical. It could be coded 0/1, but the instructor may
   still count it toward the limit of 5.
3. **Wet road and work zone:** not recommended as predictors for now (different formats;
   small groups).

## 6. Outcome by file

| File | Rows | Injury missing | Modelling rows | Injury yes | Injury rate |
|---|---|---|---|---|---|
| archive | 1,494 | 28 | 1,466 | 140 | 9.5% |
| current | 1,744 | 28 | 1,716 | 178 | 10.4% |

No significance test was run. Similar overall rates do not show that the two files select
the same kinds of crashes. The reporting thresholds are in the Order texts, which have not
been compared.
