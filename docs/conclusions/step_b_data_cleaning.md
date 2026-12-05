# Step B conclusion: data cleaning and missing values

Status: cleaning and missingness analysis done (2 December 2026). Imputation was done afterwards, once the exploratory analysis was finished: see [step_b_imputation.md](step_b_imputation.md). Format follows the STAT467 module 01 conclusion.

## Objective
One tidy table for the current ADS file, and a clear account of which values are missing and why.

## Pipeline in order
Scripts: `src/01_build_clean.py`, `src/02_tidy_checks.py`, `src/03_missingness.py`. Every removed row is in `data/processed/cleaning_log_current.csv`.

| # | Step | What we did | Why | Result |
|---|---|---|---|---|
| 0 | Load | Read the raw current file as text. | Keeps blanks and the level "None" intact. | 1,792 rows. |
| 1 | Latest version | Kept the highest version of each Report ID. | A report can be updated; old versions repeat it. | 1,745 rows (47 removed). |
| 2 | ADS only | Kept reports that name ADS as the engaged system. | The study is about ADS. | 1,745 rows (0 removed). |
| 3 | One per incident and vehicle | Kept one row per Same Incident ID and Same Vehicle ID. | Two reports of the same vehicle in the same crash count twice. | 1,744 rows (1 removed). |
| 4 | Build columns | Made the 17 columns, response `injury`. | Spec. | 28 unknown injury, 1,716 known, 178 injury. |
| 5 | Tidy checks | Duplicates, label spelling, impossible and contradictory values. | Course step B. | No impossible values; 16 contradictions flagged. |
| 6 | Missing values | Table, patterns, tests of the mechanism. | Course step B. | See results. |
| 7 | Imputation | **Not done yet.** | Exploratory analysis comes first. | |

## Definitions
- MCAR (missing completely at random): the chance of a value being missing depends on no variable.
- MAR (missing at random): it depends only on other observed variables.
- MNAR (missing not at random): it depends on the missing value itself.
- Little's MCAR test: compares the mean of each missing pattern with the mean estimated by the EM algorithm. It assumes normal data.
- Permutation test: repeats a test statistic after shuffling the missing flag 10,000 times; the p-value is the share of shuffles at least as extreme.
- Cramér's V: effect size of a chi-square statistic. For a 2 x k table it is the square root of chi-square divided by n.
- Odds ratio (OR): how many times larger the odds are in one group than in another.
- CBI: confidential business information. A company can ask NHTSA to hide three fields, including Within ODD.

## Results

### Missing values by column (script 03)
**Observation:** 1,744 rows. Within ODD has 15 missing values (0.86%), road type 1 (0.06%), vehicle movement 1 (0.06%). The other 9 predictors have none. The response `injury` has 28 unknown (1.61%). No row has two missing predictors; 1 row with unknown injury also has a missing predictor.

**Statistical evidence:** 17 of 19,184 predictor cells are missing (0.09%); 17 of 1,744 rows (0.97%) have any missing predictor.

**Conclusion:** Missing predictor values are very rare. The course rule about 5-10% missing data is an open question for the instructor.

### Why Within ODD is missing
**Observation:** All 15 missing values are redacted answers. In the raw file, all 15 rows have the confidential-information flag set for Within ODD (15 of 15). They come from six companies: Nuro 8 of 8 reports, PlusAI 2 of 2, Hyundai 1 of 1, TORC 1 of 1, Stack AV 2 of 3, Motional 1 of 15. Waymo, with 1,441 records, has none.

**Statistical evidence:** Permutation test of missing against company: chi-square 1,556.4, p = 0.0001 (smallest possible with 10,000 permutations), Cramér's V = 0.945. Mean speed of the 15 rows is 17.2 mph, against 6.3 mph for the others.

**Conclusion:** The values are missing because the company asked for confidentiality, so they depend on the company. This is not MCAR. Whether companies hide the value because of what it is (MNAR) cannot be tested: the values are hidden.

### Little's MCAR test (script 03)
**Observation:** Run on 7 variables: speed, model year, hour, month, the two contact counts and Within ODD coded 1 = Yes, 0 = No. 2 patterns: 1,729 complete rows and 15 rows missing Within ODD.

**Statistical evidence:** chi-square = 26.9, df = 6, p = 0.00015. H0: MCAR. The test has no effect size. Cautions: it assumes normal data, the counts and speed are skewed, and Within ODD has only 2 zeros.

**Conclusion:** H0 is rejected at 0.05, which agrees with the company test. Because of the cautions, the company test is the main evidence.

### Why injury is unknown
**Observation:** 28 records have unknown injury: Waymo 18 of 1,441 (1.2%), Zoox 9 of 93 (9.7%), PlusAI 1 of 2.

**Statistical evidence:** Permutation test against company: chi-square 72.6, p = 0.0377, Cramér's V = 0.204. Logistic regression of "injury unknown" on company and crash variables (28 events): Zoox OR 9.18 (95% CI 3.69 to 22.85), crash partner is a vulnerable road user OR 5.14 (1.60 to 16.53), speed per 10 mph OR 1.38 (1.04 to 1.82). Night or early hours OR 1.06 (0.47 to 2.39); no operator OR 1.59 (0.45 to 5.66).

**Conclusion:** Unknown injury is not MCAR: it is more common for Zoox, for vulnerable road users and at higher speed. With 28 events and 6 terms the estimates are uncertain. The response is not imputed.

### Duplicates and contradictions (script 02)
**Observation:** No repeated report ID, no repeated incident and vehicle ID, no labels that differ only in case or punctuation, no hour, month or speed out of range, no model year after the year following the crash. 193 rows share identical answers in all 16 columns apart from the report ID; 16 rows (8 pairs) share month, time and city with another row (corrected 5 Dec 2026 from 18: the check had read the oldest version of the 39 updated reports). 16 rows disagree on speed and movement: 11 "Stopped" with speed 1 to 27 mph, and 5 "Proceeding Straight" with speed 0.

**Statistical evidence:** The 16 rows are all Waymo in large cities, with different incident IDs and different crash partners and movements within each pair. Dates are given as month only, so same-minute coincidences are expected. The one removed duplicate is report 30410-11101 (Motional): Hyundai's report 669-11335 describes the same Motional vehicle and crash (same month, time 17:06, similar narrative, Las Vegas), with the same incident and vehicle IDs. Motional's report leaves the city blank. Both hide the Within ODD answer, so no information is lost. Speed has 51.2% zeros, 99th percentile 55.6 mph, maximum 65 mph.

**Conclusion:** The table is tidy. The 16 rows are kept. The contradictions are kept as reported and listed in `reports/tables/02_flagged_rows.csv`.

## Decisions
1. **Unknown injury is not imputed.** The 28 rows leave the modelling set. If all 28 were injuries, the injury share of all 1,744 records would be 11.8%; if none, 10.2%. The known share is 10.4%.
2. **Within ODD is almost constant** (1,727 Yes, 2 No) **and its missing values are company redactions.** Proposed: do not use it as a predictor. Not decided yet; the student decides.
3. **Road type and vehicle movement have one missing value each.** Cannot be tested. Proposed: fill after the exploratory analysis, inside the training folds. Not decided yet.
4. **No imputation before exploratory analysis**, as the course requires.
5. **Contradictory speed and movement stay as reported.** A later check will repeat the analysis without the 16 rows.
6. **The duplicate rule stays** (latest version, then the later report).
7. **No artificial missingness** unless the instructor asks.

## Limitations
- Within ODD missingness cannot be tested against the hidden value, so MAR against MNAR stays open.
- Little's test assumes normal data and is a rough check here.
- The injury-missing regression has 28 events.
- The 16 same-month-time-city rows were not checked against the narratives.
- Dates are month only, so same-day duplicates cannot be separated from coincidences.
- The reason for the speed and movement contradictions is not known.

## Likely oral questions
1. Why is Within ODD missing? The company asked NHTSA to keep it confidential; all 15 rows carry that flag, and all 8 Nuro reports are affected.
2. Is it MCAR? No: it depends on the company (V = 0.945), and Little's test rejects (p = 0.00015).
3. Can you tell MAR from MNAR? No, because the hidden values are not observed.
4. Why not impute injury? It is the outcome. Imputing it would invent the thing we study.
5. Why not impute yet? The course says to explore the data first to understand the missingness.
6. Why only 17 missing values? The current file is complete for most variables; the missingness we found is concentrated in one variable.
7. Why was one row dropped as a duplicate? Two companies reported the same vehicle in the same crash.

## References
- Little RJA (1988). A test of missing completely at random for multivariate data with missing values. Journal of the American Statistical Association 83(404): 1198-1202.
- van Buuren S (2018). Flexible Imputation of Missing Data, 2nd ed. Chapman and Hall/CRC.
- NHTSA (2025). Third Amended Standing General Order 2021-01, Instruction 7 (confidentiality claims).
