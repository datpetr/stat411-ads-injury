# Work log

What was done, what was decided and who decided. Newest day at the bottom. "AI" is Claude
Code (Claude Sonnet 5.5); "student" is the author of the project.

## 2026-11-26

### Set-up and data
- AI created the project, a `uv` environment and the build script.
- AI downloaded both NHTSA ADS files and the current data dictionary. The student asked
  about the source; the official page's links were checked in a browser and match.
- The current file is newer than the one behind the brief (1,792 rows, not 1,595). The
  student's own cleaned table is not in the project.

### Understanding the two files (current and archive)
- First table: both files stacked on the 89 shared column names.
- Student approved keeping the 11 blank-ID reports separate (archive rows).
- Archive data dictionary downloaded (student approved). Column comparison:
  [column harmonization](column_harmonization.md).
- All 51 "Verified Not Engaged" narratives read by AI. Student agreed to keep them in the
  main analysis, with a later sensitivity analysis:
  [engagement review](engagement_and_merging_review.md).
- Other people's merge code (sgotools, a robotaxi study) was read, not run.
- No cross-file duplicate found: [cross-file check](cross_file_duplicates.md).
- Reporting rules compared from the official first, second and third amendments, which the
  student downloaded: [reporting rules](reporting_rules_comparison.md).

### Decision: current file only
- **Student decided** to use the current file only (recent crashes, current rules), before
  any modelling. The archive is kept for later. This changes the brief.
- Build script now reads one file per run. Both per-file tables have the same values as the
  earlier combined table. Combined files removed; comparison work moved to
  `src/comparison/` and `reports/comparison/`.
- Committed as `a493c4d` and merged into `master` (not pushed).

### Paper and records
- AI created the paper draft (`paper/`, built by `src/paper.py`), this log, the
  [requirements checklist](planning/paper_requirements.md) and the
  [number sources](planning/numbers.md), following the STAT499 layout.

### Corrections made along the way
- Road conditions exist in both files (first said to be current only).
- The merge matched column names only, but converted answers (such as injury labels) by
  meaning.
- Property-damage reporting did not start in 2023 (a search summary said so).
- The third amendment can leave out some injury crashes, not only no-injury ones.

### Official guidelines; paper turned into the course report
- The student pasted the [official guidelines](course_guidelines.md) and asked for a
  report, not a paper. `paper/` became `report/` (build: `src/report.py`), restructured to
  Abstract, Introduction, Methods, Results, Conclusion, following steps A-G. Mentions of
  `paper/` above are history.
- Found in the guidelines: dataset link approval was due 15 November; submission is due
  27 December; if a dataset has no missing values, 5-10% must be created; Turnitin
  similarity limits apply.

### Approval
- The student confirmed that the dataset was approved. The approved link, and whether
  using only the current file was discussed, are not recorded.
- The report draft and records were committed (`ef2ea7b`), merged into `master` and pushed
  with `a493c4d`.
- At the student's request, AI rewrote the report text in simpler English. Numbers and
  structure are unchanged.

- Commits `ef2ea7b` and `c26a5bb` are pushed to GitHub. Branches were deleted; from now on
  commits go straight to `master`.

## 2026-12-02

### Step B: data cleaning and missing values
- The student pointed to the STAT467 project (`~/Documents/private/projects/stat467-skillcraft`)
  as the model for how missing values are handled. Adopted from it: a log of every removed
  row, Little's MCAR test (function adapted into `src/missing_data.py`), the
  Observation / Statistical evidence / Conclusion format and a conclusion file with
  decisions and likely oral questions. Not adopted: imputation, which the course here
  places after the exploratory analysis.
- `src/01_build_clean.py` now also writes `data/processed/cleaning_log_<source>.csv`
  (current: 47 older versions, 1 duplicate). Table values did not change.
- `src/02_tidy_checks.py`: no repeated IDs, label variants or impossible values; 16 speed
  and movement contradictions flagged and kept. The one removed duplicate is the same
  Motional vehicle reported by both Hyundai and Motional.
- `src/03_missingness.py`: 17 missing predictor values. All 15 missing Within ODD values are
  company confidentiality claims (Nuro 8 of 8); the dependence on company is strong
  (V = 0.945) and Little's test rejects MCAR. 28 unknown injury statuses depend on company,
  partner type and speed. Figure 1 added to the report.
- Written up in [step B conclusion](conclusions/step_b_data_cleaning.md); report Methods and
  Results updated (5 pages).
- At the student's request, AI built `notebooks/step_b_data_cleaning.ipynb`: it repeats
  every step of step B on the raw file and shows the outputs (executed, 0 errors). A first
  version looked up older report versions for the confidentiality flag and counted 30
  claims; fixed to use the cleaned rows (15 of 15, matching the script).
- Not done: imputation, and any change to the table, pending the decisions below.

### Step C: exploratory analysis
- `src/04_eda.py` and `src/eda_tools.py`; notebook `notebooks/step_c_eda.ipynb` (executed,
  0 errors); [step C conclusion](conclusions/step_c_eda.md). No value was filled in.
- Main findings: injury rate 10.4% (178 of 1,716). Crash partner is the strongest link
  (chi-square 100.8, V = 0.24); vulnerable road users 48.8% against 11.9% for light
  vehicles (OR 7.04, 95% CI 3.77 to 13.12). Parking lots 1.4% against streets 11.2%.
  Vehicle movement, operator type, company and year show no clear link. Numeric variables
  differ little between injury and no injury (Spearman at most 0.10). Speed is zero for 51.5%.
- Corrections made while checking: the first draft of the notebook text said 83% of records
  have a car as partner (it is 69%; 83% is Waymo's share) and 80% of model years are 2024 or
  later (it is 92.6%). Facts quoted in the report were moved into `04_facts.csv`.
- Report: Methods and Results updated with 2 figures and 2 tables (6 pages). The
  correlation heatmap, mosaic and scatter plots are in the notebook only, to save space.
- The student found the first figures confusing. Redesigned: numeric variables in bands
  with record counts on top and injury rates below; one bar chart of injury rates by crash
  circumstance with counts on the bars; a mosaic with readable labels; box plots with jitter
  only for speed above 0 and hour. The redesign showed a finding the old plots hid: records
  with 2 or more contact areas have a much higher injury rate (ADS vehicle 23%, 21 of 90;
  partner 36%, 20 of 56), also within light-vehicle partners (37% and 35% against 11%). The
  earlier text saying no numeric variable separated the groups was wrong and was corrected
  in the notebook, conclusion and report.

### Step B, part 3: imputation
- `src/imputation.py` (class `CategoricalImputer`: `fit` on training rows, `transform` on any
  rows; never uses injury), `src/05_imputation.py`, notebook `notebooks/step_b2_imputation.ipynb`,
  [conclusion](conclusions/step_b_imputation.md).
- Methods compared by hiding 10% of known values (30 repeats): logistic regression recovers
  the most (road type 74%, movement 72%) against k-NN (69%, 65%) and the most common value
  (68%, 43%). Logistic regression was used. k-NN had been the first idea; the comparison
  overturned it.
- 17 values filled and flagged in `data/processed/sgo_ads_imputed_current.csv`: street,
  proceeding straight, and 15 Within ODD answers as "Yes" (an assumption; the variable is
  still proposed to be dropped). Category shares change by at most 0.04 points; the
  chi-square tests against injury barely change.
- Report: Methods and Results got an Imputation section and Fig. 4. It is now 7 pages, so
  earlier text needs trimming before steps D to G are added (limit 8).

### Step B, part 4: predictive mean matching on numeric variables (optional test)
- The student asked about PMM. It does not apply to the 17 missing values (categories), and no
  numeric predictor has a missing value. At the student's request AI tested it anyway:
  `NumericImputer` in `src/imputation.py`, `src/06_numeric_imputation_test.py`, notebook
  `notebooks/step_b3_numeric_imputation_test.ipynb`,
  [conclusion](conclusions/step_b_numeric_imputation_test.md). Nothing was filled in and no
  saved data changed; known values were hidden in copies (30 repeats).
- Result: a trade-off. Regression and k-NN have the lowest error where the other variables are
  informative (speed 0.67 and 0.78 of the mean method's error, partner contact areas 0.57 and
  0.67). PMM has a larger error (0.76 to 1.41) but is the only method that keeps each variable's
  distribution (KS 0.016 to 0.078 against 0.107 to 0.688), keeps whole numbers (100%) and the zero
  spike of speed (50.5% zeros against 50.2% true; regression 20%, mean 0%).
- Not added to the report (page limit). Ready if the instructor requires 5-10% missing values.
- Fixed while checking: a double rounding turned a KS value of 0.107 into 0.108 in the saved table.

### Waiting on the student
- Instructor: are 17 missing predictor values (0.09% of cells) enough, or must 5-10% be
  created? If it must, the imputation comparison is repeated on that version, with PMM for
  numeric variables.
- Decide: drop `within_odd` (recommended); weather.
- Next step: D, confirmatory tests.
