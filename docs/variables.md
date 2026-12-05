# Variable dictionary

Source of the definitions: NHTSA, *SGO 2021-01 Data Element Definitions*
(`docs/SGO-2021-01_Data_Element_Definitions.pdf`); field numbers in brackets. Counts: the clean
current table, 1,744 records (`data/processed/sgo_ads_clean_current.csv`). Written 5 December
2026 during the walk-through (step 2.4); "planned" marks decisions not yet applied in the
build (see `planning/walkthrough_plan.md`).

**Unit of observation:** one ADS vehicle ("subject vehicle", SV) in one crash; the latest
version of each report.

## Dependent variable

| Column | NHTSA field | Official meaning | Our coding |
|---|---|---|---|
| `injury` | Highest Injury Severity Alleged [73] | "highest confirmed or alleged crash injury severity level resulting from the incident"; an injury of **any involved party** (occupant, other driver, pedestrian) | yes: Minor, Moderate or Serious (with or without hospitalization), Fatality (178). no: No Injuries Reported, Property Damage No Injury (1,538). Unknown -> missing (28), not imputed |

Note: "confirmed **or alleged**": the outcome is what the company reported, including
claims.

## Independent variables (candidates)

| Column | NHTSA field | Official meaning | Type | Values and our coding |
|---|---|---|---|---|
| `crash_with` | Crash With [72] | "any vehicle, non-motorist, animal, or object with which the subject vehicle came into contact" | categorical | 16 raw labels grouped by meaning: light vehicle (car, SUV, pickup, van) 1,205; heavy vehicle (heavy truck, bus) 222; vulnerable road user (motorcycle, pedestrian, cyclist, scooter, other non-motorist) 47; fixed object/animal 126; other/unknown ("Other, see Narrative", first responder vehicle) 144 |
| `roadway_type` | Roadway Type [52] | "type of road on which the subject vehicle was operating at the time of the incident" | categorical | street 1,200 ("local city or residential road not at an intersection"); intersection 343; parking lot 146 ("including on-street parking"); highway/freeway 44; parking garage 5; traffic circle 4; unpaved road 1; Unknown -> missing (1) |
| `sv_movement` | SV Pre-Crash Movement [86] | "pre-crash movement of the subject vehicle **prior to** the incident"; e.g. Stopped: "stopped and not moving"; Proceeding Straight: "moving uniformly in one direction only" | categorical | 14 values (stopped 752, proceeding straight 602, parked 132, left turn 76, …); Unknown -> missing (1). Allowed but unused: crossing into opposing lane, traveling wrong way |
| `operator_type` -> **planned `operator_present`** | Driver / Operator Type [18] | "individual responsible for the operation, fallback operation, or any part of the dynamic driving task … at the time of the incident" | binary (planned) | raw: None ("no individual is responsible", a real answer, not missing) 1,463; in-vehicle 257; in-vehicle and remote 16; remote 7; other 1. Planned: no 1,463 / yes 281, so the categorical variables stay at 5 |
| `reporting_entity` (company) | Reporting Entity [3] | "full name of the Reporting Entity filing the report" | categorical | 20 companies; Waymo 1,441, Zoox 93, Avride 89, Tesla 43, others fewer than 25 each. Grouped in step E: Waymo, Zoox, other |
| `speed_mph` | SV Precrash Speed (MPH) [90] | "speed of the subject vehicle **at the time of** the incident" | numeric | 0 to 65 mph; 0 for 51.2%. Note: movement is *before*, speed *at* the crash, so they can differ legitimately |
| `model_year` | Model Year [15] | "model year of the subject vehicle", from the VIN decoder (vPIC) or the company | numeric | 2017 to 2027; 2024 for 1,355. Vehicle age (step E) = crash year - model year; **planned: negative ages (-1, 18 records) set to 0** |
| `hour` | Incident Time (24:00) [38] | "local time at which the incident occurred" | numeric | 0 to 23 (hour of the time). Night flag (8 p.m. to 6 a.m.) and sine/cosine built in step E |
| `n_sv_contact` | SV Contact Area [92-102] | multi-select: "location of any crash contact or damage … on the subject vehicle"; "Unknown" [102]: the location "was unknown" | count | number of ticked areas out of 10 (front, front left, left, rear left, rear, rear right, right, front right, top, bottom): 0 to 6. **Planned: only "Unknown" ticked -> missing (10)** |
| `n_cp_contact` | CP Contact Area [75-85] | same for the crash partner; "blank if the Reporting Entity does not report any crash partner, other vehicle, or non-motorist" | count | 0 to 3. **Planned: only "Unknown" ticked -> missing (119)**. 0 stays 0 for fixed objects/animals (126) and pedestrians, cyclists, scooters (28): no vehicle body, so "not applicable" |

## Dropped or not used as predictors

| Column | NHTSA field | Official meaning | Why not used |
|---|---|---|---|
| `report_id` | Report ID [1] | "unique report number … used to track initial and updated reports" | identifier; kept to link records |
| `inc_year`, `inc_month` | Incident Date [36] | "month and year the incident occurred" | year has 2 values; month has no link with injury and seasonality is not the question (month: student to decide) |
| `within_odd` | Within ODD? [113] | "whether the subject vehicle was acting within its ODD [operational design domain: the conditions it is designed for] during the period 30 seconds prior to the crash through the conclusion of the crash" | almost constant (1,727 Yes, 2 No); 15 hidden as confidential business information |
| `n_weather` | Weather [61-71] | multi-select of conditions present | our count of 5 boxes has no meaning; **planned: replaced by `weather`** (see below) |
| `source_file` | - | our label of the file | constant |

## Used only for cleaning

| NHTSA field | Official meaning | Use |
|---|---|---|
| Report Version [2] | "when a Reporting Entity updates a previously filed report, a new version is created and sequentially numbered" | keep the latest version |
| Same Incident ID [40], Same Vehicle ID [17] | NHTSA identifiers that show "whether other reports regarding the same incident were filed by another Reporting Entity" | one record per crash and vehicle |
| Automation System Engaged? [21] | "whether the subject incident vehicle was in partial automation (ADAS), ADS, or unknown at the time of the crash" | ADS only (all 1,744) |
| Engagement Status [22] | "highest-level driving automation system engagement status at any time during the period 30 seconds immediately prior to the commencement of the crash through the conclusion of the crash" | 51 "Verified Not Engaged" kept (walk-through 2.3) |

## Never used: describe what happened after the crash

Any Air Bags Deployed? [87], Was Vehicle Towed? [88] and similar post-crash fields describe
the result of the crash and are part of the reporting rule. Using them to predict injury
would be leakage.

## Weather (planned new variable, decided 5 Dec)

The raw file has 11 tick boxes, Weather [61-71] ("Y" = condition present; several can be
ticked): Clear ("no adverse weather conditions") 1,267, Cloudy 248, Partly Cloudy 171, Rain 61,
Structure-Indoor ("within a building or under-cover") 5, Fog/Smoke/Haze 2, Severe Wind 1, Dust
Storm 1, Snow 0, Severe Hurricane 0, Unknown 0. Every record has at least one box; 12 have
two (cloudy + rain 11, severe wind + dust storm 1).

| Column | Type | Values and our coding |
|---|---|---|
| `weather` | categorical | one value per record, the most severe ticked condition: clear 1,272 (incl. 5 indoor), partly cloudy 171, cloudy 237, rain 61, other adverse 3. No missing values. Grouped in step E (likely clear / cloudy / adverse) |

Why kept: a self-driving car relies on sensors (cameras, lidar, radar) that rain, fog or dust
can affect differently than a human driver.

First look (not a test):

- **Adverse weather** = any condition worse than clear, cloudy or partly cloudy: rain,
  snow, fog/smoke/haze, severe wind, dust storm, severe hurricane. 64 records (rain 61). Injury:
  6 of 62 known (9.7%) against 172 of 1,654 (10.4%).
- **Wet road** (Roadway - Wet Surface Condition [59]: "a wet surface that reduced traction,
  increased stopping distances, or could lead to hydroplaning"): 39 records. Injury: 5 of 38
  (13%) against 173 of 1,678 (10.3%). It matches rain in 29 records.
- Both groups are small (about 2-4% of records), and neither shows a clear difference.
