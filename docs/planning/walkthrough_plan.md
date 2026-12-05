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
| 2 | Tidy the data (subtasks 2.1 to 2.7 below) | B, first half | preprocessing | **next** |
| 2b | **Create artificial missingness (5-10%)** in the tidy data (design below) | B, rule in section 2 | preprocessing | student decided 5 Dec; design to approve |
| 3 | EDA on the data with its missing values: univariate, bivariate, association measures, plots, where values are missing | C | preprocessing | to review |
| 4 | Missingness mechanism (MCAR/MAR/MNAR), imputation, before/after check | B, second half | preprocessing | to review; depends on the instructor |
| 5 | Confirmatory tests of the EDA questions, with assumption checks | D | preprocessing / mining | to review |
| 6 | New features, EDA on them, selection (filter, wrapper, embedded), dimension reduction; training data only | E | transformation | to review |
| 7 | Logistic regression with assumption checks; Ridge, Lasso, Elastic Net; SMOTE, ROSE, cost-sensitive | F | data mining | to review |
| 8 | Test-set evaluation, comparison, interpretation, assumptions, conclusion | G | interpretation | to review |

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
| 2.6 | Contradictions between fields: speed against movement | 16 flagged and kept (sensitivity check) |
| 2.7 | Variable building and useless columns: 116 raw columns -> 17; drop constant or near-constant ones; outcome coding | see variable decisions below |

Each subtask: what was checked, how, what was found, the decision, the oral question.

## Step 2.4 changes (decided by the student 5 Dec, to apply before step 2b)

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
| Drop in cleaning | `within_odd`, `n_weather`, `source_file`, `inc_year` | constant or almost constant (1,727 of 1,744 Yes; 1 in 1,555), one value, or only 2 years |
| Student to decide | `inc_month` | no link with injury (Spearman 0.02); never used in the models |
| ID only | `report_id` | identifier |
| Outcome | `injury` | yes = minor to fatal, no = none or property damage, unknown = missing (28) |
| Keep (10 predictors) | `crash_with`, `roadway_type`, `sv_movement`, `operator_type`, company, `speed_mph`, `model_year`, `hour`, `n_sv_contact`, `n_cp_contact` | weak ones (speed, movement, operator, model year) are left to feature selection, not dropped early |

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
