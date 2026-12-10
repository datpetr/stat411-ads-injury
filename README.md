# STAT 411 term project: injury in reported self-driving car crashes

**Study:** circumstances associated with reported injury in ADS crashes in NHTSA's current
Standing General Order dataset, collected under the third amended order. Response:
`injury` (yes/no). Results are **associations among reported crashes**: not causes, not
crash rates (counts are not normalized by miles), and not all self-driving crashes.

Official requirements: [docs/course_guidelines.md](docs/course_guidelines.md). Report due
27 December 2026. [docs/project_brief.md](docs/project_brief.md) is the first prompt
written for the AI; it used both files (see the decision below).

## Decision: current file only

Made by the student on 26 November 2026, before any modelling, to study recent crashes
under the current reporting rules. The archive file was collected under different rules
([comparison](docs/reporting_rules_comparison.md)). It is kept for later use and is not
part of the main analysis.

## Run

Interactive menu (arrow keys to move, space to select several, Enter to run):

```bash
uv run python manage.py
```

Or run the scripts one by one:

```bash
uv sync
uv run python src/01_build_clean.py                   # build the main table
uv run python src/01_build_clean.py --source archive  # build the archive table
uv run python src/02_tidy_checks.py                   # duplicates, contradictions
uv run python src/02b_create_gaps.py                  # create random gaps up to 7% per predictor
uv run python src/eda_c1_univariate.py                # EDA: one variable at a time
uv run python src/eda_c2_vs_injury.py                 # EDA: each predictor against injury
uv run python src/eda_c3_predictors.py                # EDA: predictors against each other
uv run python src/eda_c4_missingness.py               # EDA: missing values
uv run python src/step4a_little_test.py               # Little's MCAR test
uv run python src/step4b_mice.py                      # MICE imputation, 20 sets
uv run python src/step4c_diagnostics.py               # imputation diagnostics
uv run python src/step4d_sensitivity.py               # MAR against MNAR
uv run python src/step4e_final_imputed.py             # write the final imputed table
uv run python src/step4f_before_after.py              # distributions before and after
uv run python src/step4g_filled_cells.py              # list every filled cell
uv run python src/report_figures.py                   # report figures: EDA trends, sensitivity
uv run python src/report_eda_figures.py               # report figures: distributions, correlation, mosaic
uv run python src/step5a_assumptions.py               # assumption checks for the tests
uv run python src/step5a2_clt_transforms.py           # central limit theorem, transforms
uv run python src/step5b_tests.py                     # confirmatory tests
uv run python src/step5c_confounding.py               # Simpson's paradox, confounding
uv run python src/step5c_archive.py                   # replication on the archive file
uv run python src/step5c_robust.py                    # robustness and power
uv run python src/step5d_figure.py                    # replication figure
uv run python src/step6a_split_impute.py              # train/test split, imputation
uv run python src/step6b_features_eda.py              # new features and their EDA
uv run python src/step6c_scaling.py                   # scaling
uv run python src/step6d_selection.py                 # filter and wrapper selection
uv run python src/step6c2_age_scaling.py              # three scales for vehicle age
uv run python src/step6c3_scaling_plan.py             # scaling rule per column
uv run python src/step6g_selection_figures.py         # selection figures
uv run python src/step6h_boruta.py                    # Boruta check
uv run python src/step6i_dimension_reduction.py       # PCA, FAMD, LDA, t-SNE, UMAP
uv run python src/step7a_setup.py                     # folds and leakage checks
uv run python src/step7b_logistic.py                  # logistic regression
uv run python src/step7b2_assumptions.py              # logistic assumptions, Firth fit
uv run python src/step7b3_tests.py                    # coefficient and goodness-of-fit tests
uv run python src/step7b4_fit_check.py                # where the model fits
uv run python src/step7c_penalized.py                 # Ridge, Lasso, Elastic Net (about 14 min)
uv run python src/step7d_balancing.py                 # class balancing (about 10 min)
uv run python src/step7e_choice.py                    # choose the final model
uv run python src/step8a_reduction.py                 # models on PCA and FAMD components
uv run python src/step8b_fit.py                       # final fits on the training set
uv run python src/step8c_test.py                      # score the test set
uv run python src/step8d_compare.py                   # compare models on the test set
uv run python src/step8e_interpret.py                 # interpret coefficients
uv run python src/step8f_archive.py                   # score the archive file
uv run python src/report.py                           # build report/build/report.pdf
```

The numbered scripts `src/03_*.py` to `src/22_*.py` are an earlier version of the analysis,
without the created gaps. The report does not come from them, and `src/05_imputation.py`
overwrites the imputed table.

Records: [work log](docs/work_log.md), [checklist](docs/planning/report_requirements.md),
[index](docs/README.md).

Only needed to reproduce the file comparison (build both tables first):

```bash
uv run python src/comparison/02_compare_sources.py
uv run python src/comparison/03_cross_file_duplicates.py
```

## Layout

| Folder | Content |
|---|---|
| `data/raw/` | both NHTSA ADS files |
| `data/processed/` | `sgo_ads_clean_current.csv` (**main**), `sgo_ads_clean_archive.csv` (later), incident groups and a cleaning log for each; `sgo_ads_imputed_current.csv`; `sgo_ads_features.csv` (step E features with the train/test split) |
| `src/` | main analysis scripts; `missing_data.py` holds Little's test |
| `reports/figures/` | figures from the main scripts |
| `notebooks/` | `01_data_preparation`, `02_eda_c1_univariate` to `05_eda_c4_missingness`, `06_step4_imputation`, `06b_filled_cells`, `07_step5_confirmatory`, `08_step6_features_selection`, `09_step7_models`, `10_step8_evaluation` (`.ipynb`): each step shown with its results, in this order |
| `src/comparison/` | current against archive checks |
| `reports/tables/` | tables from the main scripts |
| `reports/comparison/` | tables from the comparison scripts |
| `report/` | the 5-8 page course report: sections, template, built PDF |
| `docs/` | brief, data dictionaries, order texts, notes |

Read the tables with `keep_default_na=False, na_values=['']`, otherwise the level "None" in
`operator_type` becomes missing.

## Status

| Step | State |
|---|---|
| Data build (current) | done; not verified against the student's own files |
| File comparison and reporting rules | done; led to the current-only decision |
| B cleaning and missingness mechanism ([conclusion](docs/conclusions/step_b_data_cleaning.md)) | done |
| C EDA ([conclusion](docs/conclusions/step_c_eda.md)) | done |
| B imputation ([conclusion](docs/conclusions/step_b_imputation.md)) | done (17 values; refitted inside folds when modelling) |
| PMM test on numeric variables ([conclusion](docs/conclusions/step_b_numeric_imputation_test.md)) | done, optional; nothing filled in |
| D confirmatory tests ([conclusion](docs/conclusions/step_d_confirmatory.md)) | done |
| E features and dimension reduction ([conclusion](docs/conclusions/step_e_features.md)) | done; train/test split in `data/processed/sgo_ads_features.csv` |
| F models ([conclusion](docs/conclusions/step_f_models.md)) | done |
| G evaluation ([conclusion](docs/conclusions/step_g_evaluation.md)) | done; test set scored once; report complete at 8 pages |

## Data

Downloaded 26 November 2026 from the links on
<https://www.nhtsa.gov/laws-regulations/standing-general-order-crash-reporting> (link
check done in a browser). NHTSA gives both files the same name, so they were renamed.

| File | Server `Last-Modified` | SHA-256 (first 16) |
|---|---|---|
| current | 16 November 2026 | `326809a7d3753dfd` |
| archive | 26 March 2026 | `cb2b38a21e2ce5c2` |

The page says the current files cover 16 June 2025 to 15 October 2026. Incident months in
the clean current table run from April 2025 to October 2026.

- Reports may be incomplete or unverified.
- `Report Submission Date` is when a report was **first** submitted.
- `Same Incident ID` and `Same Vehicle ID` may be unavailable or inaccurate.

## Data build

From `src/01_build_clean.py`; also in `reports/tables/01_row_counts_*.csv`.

| Step | Current (main) | Archive (later) |
|---|---|---|
| Raw rows | 1,792 | 2,295 |
| Latest version per report | 1,745 | 1,899 |
| ADS engaged | 1,745 | 1,860 |
| One row per incident and vehicle | **1,744** | 1,494 |
| Missing injury | 28 | 28 |
| Modelling rows | **1,716** | 1,466 |
| Injury = yes | 178 (10.4%) | 140 (9.5%) |
| Missing `within_odd` | 15 | 190 |
| Missing `speed_mph` | 0 | 13 |
| Missing `model_year` | 0 | 5 |
| Missing `hour` | 0 | 2 |
| Missing `roadway_type` | 1 | 2 |
| Missing `sv_movement` | 1 | 2 |

Both tables together have the same values as the earlier combined table (checked once
before removing it).

Step 4 differs from the brief: rows with blank incident and vehicle IDs are not treated as
duplicates. This affects only the archive (11 rows).

### Column rules chosen here (the brief does not define them)

- `crash_with`: light = passenger car, SUV, pickup, van; heavy = heavy truck, bus;
  vulnerable = motorcycle and all non-motorists; fixed/animal = fixed object, pole/tree,
  animal; everything else, including blank, = Other/unknown.
- `within_odd`: "Yes" = Yes; "No, see Narrative" and "Exiting ODD" = No; rest missing.
- `n_sv_contact`, `n_cp_contact`: number of marked areas, "Unknown" not counted (no
  marked area gives 0, not missing).
- `n_weather`: number of marked flags among Clear, Snow, Cloudy, Rain, Severe Wind.
- `roadway_type`, `sv_movement`, `operator_type`: raw levels, not grouped yet.
- Step 4 ties: submission date has month precision only; ties go to the higher version,
  then the higher Report ID.

`incident_groups_current.csv` maps `report_id` to `Same Incident ID`. No incident ID has
more than one row in the current table, so grouping by ID changes nothing there.

`source_file` is constant within each table and is not a predictor.

## Open issues (current-only study)

1. **Very little missing data.** Besides 28 unknown outcomes, only 17 predictor values are
   missing (`within_odd` 15, `roadway_type` 1, `sv_movement` 1). Step B (missingness tests,
   imputation, before/after comparison) will have little to work with. **Confirm with the
   instructor.** No artificial missingness unless the instructor asks for it. Note: the
   guideline says "you must randomly create missingness in 5-10%" when the data has too
   little (course_guidelines.md, lines 21-22), so without an exemption step B onwards would
   need a rerun.
2. **`within_odd` is nearly constant:** 1,727 Yes, 2 No, 15 missing. Proposed: do not use
   it. Kept in the table until reviewed.
3. **Rare categories** in `sv_movement`, `roadway_type` and `operator_type` need grouping.
4. **Few injury cases:** 178; about 142 in an 80% training split. Keep models modest.
5. **Weather is left out for now.** `n_weather` stays in the table but is 0 for many rows
   with "Partly Cloudy", which it does not count. With one file, all current weather
   columns could be used.
6. **Reporting limits** under the third amendment: some lower-damage crashes, possibly
   including some with injuries, need no report, and routine monthly updates are required
   only for the 5-day group. See [reporting rules](docs/reporting_rules_comparison.md).
7. **Manual driving at impact:** 51 rows are "Verified Not Engaged"; kept in the main
   analysis. Leaving them out changes no step D test (`src/11_robustness.py`) and the
   model test AUCs by at most 0.011 (`src/22_not_engaged.py`). See
   [engagement review](docs/engagement_and_merging_review.md).
8. **Step order.** The plan lists imputation (B) before EDA (C), but the course rule says
   EDA comes first. Suggested: missingness table and tests, EDA, then imputation, refitted
   inside CV folds for modelling.
9. **Snapshot.** The brief's counts come from an older release.

## Notes on the archive and the earlier combined data

For later use and for explaining the decision. Their counts refer to the combined data.

- [Reporting rules comparison](docs/reporting_rules_comparison.md)
- [Column harmonization](docs/column_harmonization.md)
- [Cross-file duplicate check](docs/cross_file_duplicates.md)
- [Engagement and merging review](docs/engagement_and_merging_review.md)

## AI tools used

| Tool | Used for |
|---|---|
| Claude Code (Claude Sonnet 5.5) | project setup, data download, build and comparison scripts, data checks, reading data dictionaries, reporting orders and 51 crash narratives, web research, project notes |
