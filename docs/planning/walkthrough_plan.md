# Walk-through plan: the project step by step (KDD order)

Started 5 December 2026. The student goes through the whole project in the order of the
work, checks each step against the guidelines, and decides what to keep or change. Nothing
is rerun until the instructor answers the 5-10% missingness question (see "Open").

KDD stages: selection -> preprocessing -> transformation -> data mining ->
interpretation/evaluation.

## Order of work

The guideline letters are not the order of work: B is split in two, with C in the middle,
because the EDA must come before imputation.

| # | Step | Guideline | KDD stage | State |
|---|---|---|---|---|
| 1 | Problem, aim, unit, dependent and independent variables | A | selection | **done** (5 Dec: unit, injury coding, imbalance added to the report) |
| 2 | Tidy the data (subtasks 2.1 to 2.7 below) | B, first half | preprocessing | **done 5 Dec** (changes applied to the build) |
| 2b | **Create artificial missingness (5-10%)** in the tidy data (design below) | B, rule in section 2 | preprocessing | **done 5 Dec** (`src/02b_create_gaps.py`): student chose "top up each predictor to 7%" (guideline "5-10% of the data"; a first version with 7% of all known cells left partner contact areas at 12.8%). MCAR lottery within each column, seed 411; 1,211 cells created (3 in partner contact areas); 7.0% of predictor cells, 5.3% of all cells; 960 records (55%) with a gap, 773 complete with known injury; checks: 2 of 47 p < 0.05 (2.4 expected); Little p = 0.97. Open: ask the instructor whether 5-10% means cells or records. Files: `sgo_ads_gaps_current.csv`, `missing_mask_current.csv`. Within ODD and month not touched (may be dropped). Steps 3 on use the gaps file |
| 3 | EDA on the data with its missing values: univariate, bivariate, association measures, plots, where values are missing | C | preprocessing | **done 5 Dec** (C1-C4, `4af6da6`): results in [eda_plan.md](eda_plan.md), conclusions in [step_c_eda.md](../conclusions/step_c_eda.md), notebooks `01`-`05`. Within ODD and month dropped |
| 4 | Missingness mechanism (MCAR/MAR/MNAR), imputation, before/after check | B, second half | preprocessing | **done 5 Dec** (`src/step4a`-`step4e`): Little's test on the whole data rejects MCAR (chi-square 3,360.6, df 2,438, p < 0.001; cause: partner contact areas, MAR given the partner); MICE, 20 sets (MAR); diagnostics fine; sensitivity (13 scenarios, delta adjustment): MAR or MNAR does not change the conclusions, so the gaps are treated as MAR. Final table `sgo_ads_imputed_current.csv` (set 1), 20 sets `mice_mar_current.csv`. Before/after: largest share change 0.26 points, EDA links unchanged (`step4f`). Report and notebook `06` done. Conclusions in [step_b_imputation.md](../conclusions/step_b_imputation.md) |
| 5 | Confirmatory tests of the EDA questions, with assumption checks | D | preprocessing / mining | **done 6 Dec** (`src/step5a`-`step5d`): 14 main tests (Holm), 11 significant; assumptions shown (CLT by simulation, Welch t / Welch ANOVA, no transform needed); no Simpson's paradox, operator confounded by company; archive replication 8 of 14 (night does not replicate, exploratory); robustness and power done. Conclusions in [step_d_confirmatory.md](../conclusions/step_d_confirmatory.md), notebook `07`, report Results (Confirmatory) rewritten. Plan: [step_5_test_plan.md](step_5_test_plan.md) |
| 6 | New features, EDA on them, scaling, selection (filter, wrapper; embedded in step 7), dimension reduction; training data only | E | transformation | **split, features, scaling, filter, wrapper done 6 Dec** (`src/step6a`-`step6g`; 7 features, 13 columns; notebook `08`, report Features section updated; conclusions in [step_e_features.md](../conclusions/step_e_features.md)); **dimension reduction (PCA, t-SNE, UMAP) run, to discuss next**. Plan: [step_6_plan.md](step_6_plan.md) |
| 7 | Logistic regression with assumption checks; Ridge, Lasso, Elastic Net; SMOTE, ROSE, cost-sensitive | F | data mining | **done 6 Dec** (7.1 to 7.7: setup, logistic fits, assumptions with Firth fix, coefficient and fit tests, Ridge/Lasso/Elastic Net, balancing, final choice = Ridge, imbalanced, Full set; notebook `09`, conclusions [step_f_models.md](../conclusions/step_f_models.md)); step 8 (test set once) next. Plan: [step_7_plan.md](step_7_plan.md) |
| 8 | Test-set evaluation, comparison, interpretation, assumptions, conclusion | G | interpretation | **done 6 Dec** (8.1 to 8.7: PCA and FAMD in the 15 folds, final fits, test set scored once, comparisons, coefficients and assumptions, archive check; final model AUC 0.658 on the test set, 0.707 on the archive file; notebook `10`, conclusions [step_g_evaluation.md](../conclusions/step_g_evaluation.md), report test paragraph, Table VIII, conclusion and abstract rewritten). Plan: [step_8_plan.md](step_8_plan.md) |

For each step: what was done, why, the evidence, how it maps to the guideline, and what
could be asked in the oral exam.

## Step 2 subtasks: tidying

| # | Subtask | Result so far |
|---|---|---|
| 2.1 | Report versions: keep the latest version of each report | **done 5 Dec.** 1,792 -> 1,745 rows; 47 older versions in the cleaning log; 39 reports had 2 to 5 versions; updates changed the injury status of 7 crashes (5 no to yes). Added to the report (Results, Data Cleaning) |
| 2.2 | Duplicates: repeated report IDs; one vehicle reported twice; identical rows; same crash, two vehicles | **done 5 Dec.** 0 repeated IDs; 1 vehicle reported by its operator (Motional) and manufacturer (Hyundai), 1,745 -> 1,744; 193 identical rows (83 groups, all Waymo) and 16 same month/time/city rows (8 pairs, different incident IDs) kept. Bug fixed in `02_tidy_checks.py` (read the oldest version of updated reports; 18 -> 16). Added to the report |
| 2.3 | Scope: ADS engaged; engagement status | **done 5 Dec.** All 1,744 are ADS (filter removes nothing). Engagement: 1,689 verified engaged, 51 verified not engaged (safety driver took over just before impact; 7 injuries), 2 alleged, 2 unknown. **Student decided: keep all**, because they belong to NHTSA's population (ADS engaged within 30 s before the crash) and the situation often arose while the ADS drove; leaving them out changes no conclusion. Stated in the report introduction (Data Source) |
| 2.4 | Label inconsistencies: case, punctuation, spelling variants; every column listed with all its values | **reviewed 5 Dec; changes decided, not yet applied (see "Step 2.4 changes").** 0 spelling variants (exact and >80% similar). Found: "Unknown" contact areas counted as 0 |
| 2.5 | Impossible values: hour, month, speed, model year, one vehicle with two model years; logic checks for every column | **reviewed 5 Dec.** No impossible values. Decided: vehicle age (crash year - model year) is -1 for 18 records (model year sold the autumn before) -> **set to 0** ("new, under one year"), in step 6 (`feature_tools.build_features`); `model_year` itself stays unchanged |
| 2.6 | Contradictions between fields: speed against movement | **done 5 Dec; decided: correct the 3 errors from the narrative, not yet applied (see "Step 2.6").** 32 records checked against their narratives: 28 plausible, 3 clear movement-label errors, 1 doubtful speed |
| 2.7 | Variable building and useless columns: 116 raw columns -> 17; drop constant or near-constant ones; outcome coding | **done 5 Dec, applied with 2.4 and 2.6.** 16 columns. Student: drop a variable only after the EDA has shown it is not linked to injury, so `within_odd` and `inc_month` stay until step 3; only `source_file` (one value, not a crash variable) is dropped |

Each subtask: what was checked, how, what was found, the decision, the oral question.

## Step 2.4 changes (decided by the student 5 Dec, applied 5 Dec)

1. **Contact areas "Unknown" -> missing.** The build counts ticked boxes and ignores
   "Unknown", so a record with only "Unknown" ticked gets 0. Rule: if "Unknown" is ticked
   and no real area is, the count is missing.
   - `n_sv_contact`: 10 of the 10 zeros become missing (an ADS vehicle in a crash cannot have
     0 areas).
   - `n_cp_contact`: 119 of the 273 zeros become missing (111 with partner "Other/unknown").
   - The other 154 partner zeros stay 0: fixed objects/animals (126) and vulnerable road
     users (28) have no vehicle body, so 0 means "not applicable", not unknown. Setting them
     to missing would make imputation invent areas for poles and pedestrians.
   - Effect: 129 new real missing values (from 17 to 146 predictor cells, before dropping
     columns); they go through the missingness analysis and imputation like the others.
2. **All text labels in lower case**, set in `01_build_clean.py` ("Waymo LLC" -> "waymo
   llc", "Light vehicle" -> "light vehicle", "None" -> "none"). Every script that compares
   labels changes in the same edit (`01`, `02`, `03`, `04`, `07`, `08`, `10`, `11`, `13`,
   `confirm_tests.py`, `feature_tools.py`, about 74 places), and the notebooks. The report
   keeps normal capitalisation. Check after the change: same counts per level as before.
3. **First responder vehicles (11) stay in "other/unknown"**: the label does not say
   whether they are light or heavy vehicles.
4. **Weather kept as one standardized column** (student, 5 Dec: self-driving sensors may
   behave differently in rain or fog). `weather` replaces `n_weather` in the build: one value
   per record from the 11 tick boxes [61-71], the most severe condition winning when two are
   ticked. Values: clear 1,272 (incl. 5 structure-indoor), partly cloudy 171, cloudy 237,
   rain 61 (incl. 11 cloudy + rain), other adverse 3 (fog/smoke/haze 2, severe wind + dust
   storm 1). No missing values. Grouping (likely clear / cloudy / adverse) in step 6, checked
   in the EDA.
6. **Operator type becomes binary `operator_present`** ("yes" 281 / "no" 1,463), in the clean
   table (student, 5 Dec). The categorical variables stay at the guideline's maximum of 5:
   crash partner, road type, movement, company, weather.
7. **No encoding before step 6.** Cleaning only standardizes labels; categories stay as text
   through the EDA, imputation and tests. Dummy coding (reference level = most common level
   in the training data) happens in the model pipelines, fitted inside each CV fold.
5. **Safety check in the build:** stop with an error if a crash-partner label is not in the
   mapping (as for injury), instead of putting it silently into "other/unknown".

Checked and kept: speed 0 is real (stopped vehicles); no other numeric column has zeros;
model year 2027 (1 Zoox record, Sep 2026) is plausible.

## Step 2.6: movement against speed (student chose option 1, 5 Dec; apply with the 2.4 changes)

NHTSA definitions [3]: movement [86] is the movement *prior to* the crash, speed [90] the
speed *at the time of* it. So a small mismatch can be real (a car "proceeding straight"
that braked to 0, a "stopped" car creeping at 1-3 mph). Each flagged record was checked
against its own narrative (the company's text in the same report).

| Group | Records | Narrative says | Verdict |
|---|---|---|---|
| Proceeding straight, 0 mph | 5 | queued, yielding, braked, parked at the curb | plausible, keep |
| Stopped, 1-3 mph | 7 | creeping, starting off, hard stop | plausible, keep |
| Stopped, 5 mph (30410-16264) | 1 | braked hard, hit from behind while slowing | plausible, keep |
| Turning, lane change, merging, other at 0 mph | 15 | stopped to yield or in a queue during the maneuver | plausible, keep |
| Stopped, 8 mph (30270-16298) | 1 | "slowed to a stop" in standing water, then hit | doubtful speed; keep as reported |
| Stopped, 8 mph (30270-16654) | 1 | completing a left turn into a parking lot | **movement error** -> making left turn |
| Stopped, 27 mph (13781-11787, Tesla) | 1 | "proceeding straight" toward a green light | **movement error** -> proceeding straight |
| Backing, 0 mph (13781-15342, Tesla) | 1 | ADS stopped; the SUV ahead reversed into it | **movement error** -> stopped |

Options for the 3 errors:
1. **Correct the movement from the narrative** (recommended): the narrative is the
   reporter's own account in the same report; each change goes into the cleaning log with
   the quoted reason.
2. Set the movement to missing and let imputation fill it.
3. Keep as reported (the sensitivity check already showed the 16 flagged records change
   nothing).

Speed is never changed: it is the measured value, and the doubtful 8 mph cannot be checked.

## Step 2.7: the columns of the clean table (applied 5 Dec)

The student's rule: a variable is dropped only after the EDA has checked its link with
injury. So `within_odd` and `inc_month` stay in the clean table and are decided in step 3
(the numbers below are the first evidence). The table first proposed for the 17 columns:

| Column now | Plan | Reason |
|---|---|---|
| `report_id` | keep (ID only) | identifies the record; never a predictor |
| `source_file` | **drop** | one value ("current") |
| `inc_year` | **keep as a helper, not a predictor** | needed for vehicle age (crash year - model year) and as a stratum for the Simpson's paradox check; 2025 vs 2026 injury share 11.0% vs 10.1%, p = 0.60 |
| `inc_month` | **drop** (recommended) | no link with injury (chi-square p = 0.63, V = 0.07); the file covers Apr 2025 - Oct 2026, so Jan-Mar exist only for 2026 and Nov-Dec only for 2025: "month" mixes season with fleet growth and cannot be read as a season |
| `reporting_entity` | keep, renamed `company` | 20 levels; grouped (waymo / zoox / other) in step 6 after the EDA |
| `injury` | keep (outcome) | yes / no; 28 unknown stay missing |
| `crash_with`, `roadway_type`, `sv_movement` | keep | categorical predictors; rare levels grouped in step 6 |
| `operator_type` | **replace by `operator_present`** | decided in 2.4 (yes 281 / no 1,463) |
| `within_odd` | **drop** | almost constant (1,727 yes, 2 no, 15 hidden) |
| `n_weather` | **replace by `weather`** | decided in 2.4 |
| `speed_mph`, `model_year`, `hour` | keep | numeric predictors |
| `n_sv_contact`, `n_cp_contact` | keep | counts; "Unknown" -> missing (2.4) |

Applied: 16 columns = `report_id`, `inc_year` (helper), `injury`, 11 candidate predictors
(5 categorical: crash partner, road type, movement, company, weather; 1 binary: operator
present; 3 numeric: speed, model year, hour; 2 counts: contact areas of the ADS vehicle and
of the partner) and 2 variables to decide in the EDA (`within_odd`, `inc_month`).
`reporting_entity` keeps its name (scripts 04, 10, 13 build their own `company` column).
New features (vehicle age, night flag, hour sine/cosine, bands) wait for step 6.

## Applied 5 Dec: build changes of 2.4, 2.6 and 2.7

- `01_build_clean.py`: contact count missing when only "Unknown" is ticked (current: 10 ADS,
  119 partner; archive: 15, 145); `weather` (5 levels, archive has 15 missing); 
  `operator_present`; all labels lower case; error on an unmapped crash-partner label; 3
  movement labels corrected and written to the cleaning log (`action = fix_value`);
  `source_file`, `operator_type`, `n_weather` removed.
- Checked against the old table: every other value unchanged (labels only lower-cased).
- Scripts updated for the new labels and columns: `02`, `03`, `04`, `06`, `07`, `08`, `10`,
  `11`, `13`, `18`, `19`, `confirm_tests.py`, `feature_tools.py`, `imputation.py`. Scripts
  `01` to `13` were run. Derived group names ("Parking", "Street/other", "Waymo") keep their
  spelling.
- `03_missingness.py` now also reports the missing partner contact areas (111 of 119 with
  partner "other/unknown"); `06` tests on the complete records only.
- **Not yet:** the imputed file still has missing contact counts (05 fills categories
  only), so `14` to `22` cannot run until step 4; the notebooks are updated when each step
  is rerun.
- Tidy check numbers after the change: identical rows 145 (was 193: weather now has more
  detail and the "Unknown" contact areas are missing); "stopped" above 0 mph 9 (was 11).

## Step 2b: artificial missingness (design to approve)

Why here: after tidying (rows removed in tidying would otherwise take created gaps with
them) and before the EDA (the guideline wants the EDA on the data with its gaps, to study
the mechanism). Current share: 17 of 19,184 predictor cells (0.09%), 17 of 1,744 records.

| Choice | Recommendation | Alternative |
|---|---|---|
| Share | 7% of predictor cells (middle of 5-10%) | 5% (least change) or 10% |
| Mechanism | MCAR: each cell removed with the same probability (guideline: "randomly create") | part MAR (probability depends on another variable), to make the mechanism analysis more interesting |
| Columns | the 10 kept predictors, numeric and categorical | categorical only |
| Outcome | never removed (the 28 unknown outcomes stay as they are) | - |
| Real gaps | the 17 real gaps kept; the analysis then has real MAR gaps (by company) and created MCAR gaps | - |
| Seed | 411, saved so the gaps can be rebuilt | - |
| Record | a mask file of the created gaps, so imputation accuracy can be checked against the true values | - |

Consequence: steps 3 to 8 are rerun on the new data; every number in the report from
part B onwards changes.

## Variable decisions (step 1 and 2, proposed 5 Dec)

| Group | Variables | Reason |
|---|---|---|
| Dropped in cleaning | `source_file` | one value |
| Decide in the EDA (step 3) | `within_odd`, `inc_month` | almost constant; no link and mixes season with period (first evidence) |
| Replaced | `n_weather` -> `weather`, `operator_type` -> `operator_present` | decided in 2.4 |
| ID and helper | `report_id`, `inc_year` | identifier; year for vehicle age and as a stratum |
| Outcome | `injury` | yes = minor to fatal, no = none or property damage, unknown = missing (28) |
| Keep (11 predictors) | `crash_with`, `roadway_type`, `sv_movement`, company, `weather`, `operator_present`, `speed_mph`, `model_year`, `hour`, `n_sv_contact`, `n_cp_contact` | weak ones (speed, movement, operator, model year) are left to feature selection, not dropped early |

## Open

- **5-10% missingness rule** (guideline: "you must randomly create missingness in
  5-10% of the data"; we have 0.09% of predictor cells). The student decided on 5 Dec to
  create the gaps (step 2b); steps 3 to 8 are rerun.
- **Imputation sentence:** Methods and the README say the imputation is refitted inside
  the CV folds; it was done once before the split. Fix in step 4.
- **Uncommitted:** SMOTE-NC correction (report results, step G conclusion), part A
  additions, work log entry.
- **Report written ahead of the data (5 Dec):** the introduction (Table I: weather,
  operator present), Methods and Results "Data Cleaning" describe the decided 2.4/2.5
  changes; the build has not been rerun yet, so Missing Data, EDA, tests and models still
  show the old numbers until the rerun after step 2b.
- **Report length (formatting pass, later):** 9 pages since the 2.3 sentence in the
  introduction (two references on page 9). The student wants the procedure first, formatting
  later. Candidate: the 51-records clause in the conclusion now repeats the introduction.
- `docs/engagement_and_merging_review.md` still says the sensitivity analysis is not done
  (done: `11_robustness.py`, `22_not_engaged.py`); the student's check of the 51
  narratives is still open.
- Records to update after the walk-through: README (archive use, open issues, AI table),
  docs/README (steps E-G), checklist.
