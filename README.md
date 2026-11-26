# STAT 411 term project: injury in reported self-driving car crashes

NHTSA Standing General Order, ADS reports. Response: `injury` (yes/no). Results are
**associations only**: not causes, and not crash rates (counts are not normalized by miles).

Full requirements: [docs/project_brief.md](docs/project_brief.md).

## Run

```bash
uv sync
uv run python src/01_build_clean.py
```

## Layout

| Folder | Content |
|---|---|
| `data/raw/` | the two NHTSA ADS files |
| `data/processed/` | cleaned tables |
| `src/` | one script per step |
| `reports/` | figures and tables written by the scripts |
| `paper/` | the 5-8 page report |
| `docs/` | project brief, NHTSA data dictionary |

## Status

| Step | State |
|---|---|
| Data build and check | run on a newer snapshot; **not yet verified against the student's files** |
| B missing data, C EDA, D tests, E features, F models, G evaluation | not started |

## Data

Downloaded 26 November 2026. The current file has been renamed `..._current.csv` and the
archive file `..._archive_2021_2025.csv`, because NHTSA gives both the same name.

Source of truth:
<https://www.nhtsa.gov/laws-regulations/standing-general-order-crash-reporting>.
**Checked 26 November 2026** in a browser: the page's ADS links (current and archive) and
its data dictionary link are the URLs used here. Server `Last-Modified`: current file
16 November 2026, archive 26 March 2026. The archive section links its own data
dictionary, which has not been downloaded.

What the page says (relevant to the report):

- Current files cover 16 June 2025 to 15 October 2026; earlier data are in the archive.
  The split follows the third amendment to the Order (effective 16 June 2025).
- Counts are not normalized by vehicles or miles. Reports may be incomplete or unverified,
  and one crash may have several reports.
- `Report Submission Date` is when the report was **first** submitted. So "latest
  submission" in step 4 means the most recently first-submitted report, not the latest
  update.
- `Same Incident ID` and `Same Vehicle ID` may be unavailable or inaccurate, for example
  when the VIN is missing.
- Companies may request confidentiality for the automation feature version, within-ODD
  status and narrative.

| File | SHA-256 (first 16) |
|---|---|
| current | `326809a7d3753dfd` |
| archive | `cb2b38a21e2ce5c2` |

## Data build: this snapshot against the brief

From `src/01_build_clean.py`; also in `reports/tables/01_row_counts.csv`.

| Quantity | Rebuilt | Brief |
|---|---|---|
| Current file rows | 1,792 | 1,595 |
| Archive file rows | 2,295 | 2,295 |
| Shared columns | 89 | 89 |
| Stacked | 4,087 | 3,890 |
| Latest version per report | 3,644 | 3,450 |
| ADS engaged | 3,605 | 3,411 |
| One row per incident and vehicle | 3,228 | 3,034 |
| Missing injury | 56 | 53 |
| Modelling rows | 3,172 | 2,981 |
| Injury = yes | 318 (10.0%) | 297 (10.0%) |
| Missing `within_odd` | 200 | 199 |

Missing `speed_mph` (9), `model_year` (3), `hour` (2), `roadway_type` (3) and
`sv_movement` (3) are the same as in the brief.

`sgo_ads_clean.csv`, the table the brief says to start from, is not in the project.
The script writes `sgo_ads_clean_rebuilt.csv`. Read it with
`keep_default_na=False, na_values=['']`.

### Column rules chosen here (the brief does not define them)

Compare these with the student's table before using the rebuilt one.

- `crash_with`: light = passenger car, SUV, pickup, van; heavy = heavy truck, bus;
  vulnerable = motorcycle and all non-motorists; fixed/animal = fixed object, pole/tree,
  animal; everything else, including blank, = Other/unknown.
- `within_odd`: "Yes" = Yes; "No, see Narrative" and "Exiting ODD" = No; rest missing.
- `n_sv_contact`, `n_cp_contact`: number of marked areas, "Unknown" not counted (no
  marked area gives 0, not missing).
- `n_weather`: number of marked flags among Clear, Snow, Cloudy, Rain, Severe Wind.
- `roadway_type`, `sv_movement`, `operator_type`: raw levels, not grouped.
- Step 4 ties: submission date has month precision only; ties go to the higher version,
  then the higher Report ID.

`incident_groups.csv` maps `report_id` to `Same Incident ID`, which is not one of the
17 columns.

## Open issues

1. **Snapshot.** The brief's counts come from an older current file. A cut by submission
   month cannot reproduce 1,595 rows (1,520 through August 2026, 1,665 through September).
2. **Step 4 merges unrelated reports.** 11 archive rows have both IDs blank. The rule as
   written keeps only one of them. The 10 rows inspected with blank IDs in the printout
   differ in company, city or incident month. The script follows the brief;
   `KEEP_BLANK_ID_ROWS = True` keeps them all (3,238 rows).
3. **`n_weather` depends on the source file.** It is 0 for 10.2% of current-file rows and
   0.9% of archive rows. The current file has weather options that are not among the shared
   columns: of 188 raw current-file rows with none of the five shared flags, 181 have
   "Partly Cloudy". As defined, the variable partly measures which form was used.
4. **`within_odd` is nearly constant.** 3,020 Yes, 8 No, 200 missing. With only 8 "No"
   before the train/test split, its coefficient cannot be estimated reliably.
5. **Step order.** The plan lists imputation (B) before EDA (C), but the course rule says
   EDA comes first. Suggested order: missingness table and tests, EDA, then imputation.
   Imputation compared in B is descriptive; for modelling it is refitted inside CV folds.
6. **Grouped CV.** Only 2 non-blank incident IDs have more than one row, so grouping will
   change little. Blank IDs must each be their own group.
7. **Reporting rules differ between the two files.** The page says the third amendment
   changed the reporting requirements. If the injury or damage threshold changed, which
   crashes get reported differs between archive and current, and that can affect the
   injury rate. To do: compare the old and new Order texts, and check `source_file` and
   `inc_year` as confounders. Injury rate by source file: not computed. The page's two
   summaries of the current ADS criteria are worded differently, so cite the Order itself.

## AI tools used

| Tool | Used for |
|---|---|
| Claude Code (Claude Sonnet 5.5) | project setup, data download, build script, data checks, this README |
