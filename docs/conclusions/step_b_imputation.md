# Step B conclusion, part 3: missingness mechanism and imputation (walk-through step 4)

Status: done (5 December 2026), after the EDA (C1-C4). Replaces the version of 2 December
(17 gaps, single logistic imputation).
Data: `data/processed/sgo_ads_gaps_current.csv` (1,744 records, 11 predictors, each 122 missing
= 7.0%; 28 unknown injuries).
Code: `src/step4a_little_test.py`, `src/step4b_mice.py`, `src/step4c_diagnostics.py`,
`src/step4d_sensitivity.py`, `src/step4e_final_imputed.py`, `src/step4f_before_after.py`.
Notebook: `notebooks/06_step4_imputation.ipynb`.
Tables: `reports/tables/4a_*`, `4b_*`, `4c_*`, `4d_*`. Figures: `reports/figures/step4_imputation/`.
Imputed data: `data/processed/mice_mar_current.csv` (20 sets), `sgo_ads_imputed_current.csv` (set 1).

## Objective
Find out how the values are missing (MCAR, MAR or MNAR), fill them in with a suitable method,
check that the filled data look like the observed data, and show whether the assumption about
the mechanism changes the conclusions.

## Definitions
- MCAR: a value is missing completely at random, unrelated to any variable.
- MAR: whether a value is missing depends only on observed variables.
- MNAR: whether a value is missing depends on the missing value itself; it cannot be tested from the data.
- Little's MCAR test: compares the means of the variables across the missing-data patterns; a small p-value rejects MCAR. It cannot tell MAR from MNAR.
- MICE (multiple imputation by chained equations): each variable with gaps is predicted from all the others, in cycles, and several completed data sets are made.
- PMM (predictive mean matching): a missing number takes the real value of one of the 5 known records whose predicted value is closest.
- Rubin's rules: combine the results of the imputed sets; the variance adds the within-set and between-set parts.
- Delta adjustment: shift the imputed values away from what MAR gives, to imitate MNAR.

## What was done
| # | Step | What we did | Why |
|---|---|---|---|
| 1 | Little's MCAR test | On the whole data set (11 predictors and injury, categories as 0/1 columns, rare levels joined), then on subsets | To test whether the gaps are MCAR; the subsets find which variable causes a rejection |
| 2 | MICE | 20 imputed sets, 10 cycles; categories from a logistic model, numbers by PMM; each model refitted on a bootstrap sample; rule "fixed object has 0 partner contact areas"; injury used as a predictor, its 28 imputed values left out of the analysis | Little's test rejected MCAR, so a method valid under MAR is needed |
| 3 | Diagnostics | Trace plot; observed against imputed values (chi-square or KS per imputed set, median p); accuracy on known values that were masked | Convergence and plausibility of the filled values |
| 4 | Sensitivity | One logistic model of injury, pooled by Rubin's rules, under 13 scenarios: complete cases; MAR; partner contact areas -1, +1, all missing 0, all missing 2; unknown injury odds x 0.5, 2, 4, 10, all yes, all no | MNAR cannot be tested, so we check whether it would change the answer |
| 5 | Final table | Imputed set 1 with a flag `<variable>_imputed` per filled cell | Feature and model steps need one table |
| 6 | Before and after | Each whole column before (known values) and after imputation (known + filled): shares, mean, SD, quartiles, skewness; chi-square or KS per imputed set; EDA links (Cramér's V, eta, point-biserial r, injury share per level) rerun | Guideline: the distribution after imputation must be very similar; the EDA results must still hold |

## Results

### Little's MCAR test
**Observation:** The whole data set is not MCAR. The rejection comes from partner contact areas.
**Statistical evidence:** Whole data set chi-square 3,360.6, df 2,438, p < 0.001. Without partner contact areas p = 0.037; without partner contact areas and injury (10 predictors) 1,416.7, df 1,504, p = 0.95. Partner contact areas with the crash partner 827.9, df 5, p < 0.001; ADS contact areas with the partner p = 0.83.
**Conclusion:** MCAR is rejected. Ten predictors look MCAR; the gaps in partner contact areas depend on the crash partner (101 of 131 in "other/unknown", EDA C4), which is MAR given the partner. The unknown injuries are borderline and may be MNAR. So complete-case analysis is not safe, and the imputation must use the partner.

### MICE diagnostics
**Observation:** MICE settles quickly; filled values look like the observed ones.
**Statistical evidence:** Trace plot: no trend over 10 cycles, the 20 lines mix. Observed against imputed: median p from 0.07 (speed, imputed mean 5.0 against 6.5 mph) to 1.0; no variable differs. Partner contact areas: fewer imputed zeros, as expected, since the gaps are in "other/unknown" partners. Accuracy on 1,211 masked known values: crash partner 64% correct (most common level 68%), road 57% (65%), operator 87% (83%), movement 49% (37%).
**Conclusion:** The imputation converged and the distributions stay very similar. MICE is not better at guessing the exact value than the most common level, but it is not meant to be: it draws plausible values so that the spread and the uncertainty are kept.

### Sensitivity: MAR or MNAR
**Observation:** The odds ratios hardly move between the MAR and MNAR scenarios; complete cases differ much more.
**Statistical evidence (OR, MAR; range over the MNAR scenarios):**
| Predictor | Complete cases | MAR | MNAR range |
|---|---|---|---|
| Vulnerable road user | 4.8 | 8.5 | 7.2 - 9.1, all p < 0.001 |
| Heavy vehicle | 0.28 | 0.32 | 0.31 - 0.33 |
| Parking lot | not estimable (0 injuries) | 0.10 (p = 0.02) | 0.08 - 0.11 |
| ADS contact 2+ | 4.9 | 2.8 | 2.2 - 3.6, all p < 0.05 |
| Partner contact 2+ | 6.4 | 4.4 | 2.3 - 4.6, all p < 0.05 |
| Operator present | 2.0 | 1.7 (p = 0.11) | 1.2 - 1.8, none significant |
| Model year 2023 or older | 0.53 | 1.5 (p = 0.21) | 1.5 - 2.0, significant only if all 28 unknown injuries were "yes" |
| Night (21-2 h) | 1.5 | 1.47 (p = 0.04) | 1.43 - 1.49, p 0.04 - 0.06 |
Injury rate 10% to 12% across the scenarios.
**Conclusion:** No conclusion changes when the gaps are assumed MNAR instead of MAR, even in the extreme cases. **So the empty cells can be treated as MAR and imputed with MICE.** Dropping incomplete records (773 left) would change the results more than any MNAR scenario.

### Before and after imputation
**Observation:** The distributions and the EDA links stay practically the same; no empty predictor cell is left (only the 28 unknown injuries, on purpose).
**Statistical evidence:** Largest change of a category share 0.26 percentage points (movement "stopped" 43.5% to 43.3%); speed mean 6.49 to 6.39, SD 11.1 in both, zeros 50.3% to 51.1%; model year, hour and the counts unchanged to two decimals; every test median p at least 0.94. Links: crash partner - injury V 0.240 to 0.233, company - operator 0.717 to 0.707, partner - partner contact areas eta 0.728 to 0.733, largest change 0.024 (road type - speed); vulnerable road users injured 48.8% to 47.6%, parking lots 0.7% in both.
**Conclusion:** The distribution after imputation is very similar to before, as the guideline requires, and the EDA conclusions (C2, C3) hold on the imputed data. The imputation neither creates nor removes links.

## Why MICE
1. **MCAR is rejected**, so complete-case analysis can be biased, and it would also drop 55% of the records.
2. **Valid under MAR:** each gap is predicted from all other variables, so the link between partner contact areas and the partner is used.
3. **Mixed data:** a separate model per variable (logistic for categories, PMM for numbers); PMM only gives real observed values, so counts stay whole and skewed speed stays skewed.
4. **Keeps the uncertainty:** 20 sets and Rubin's rules give honest standard errors; a single fill (mean, mode) makes the data look more certain and shrinks the spread.
5. **Allows a sensitivity analysis:** the delta shift shows what MNAR would do.

## Decisions
1. Gaps treated as MAR; imputed with MICE.
2. Tests and pooled models use the 20 sets (`mice_mar_current.csv`) with Rubin's rules.
3. Features and prediction models use one table (`sgo_ads_imputed_current.csv`, set 1).
4. The 28 unknown injuries are imputed only as helpers and are left out of every analysis.
5. For the prediction models (step 7) the imputation is refitted on the training split without injury as a predictor, so the test set does not leak the outcome.

## Limitations
- MNAR cannot be proved or ruled out; the sensitivity analysis only shows that plausible departures do not matter.
- Only 3 masked partner-contact values, so their accuracy cannot be judged.
- The imputation models have no interaction terms; the partner interactions found in C3 are not built in.
- The night band was chosen after looking at the data.

## Likely oral questions
1. Is the data MCAR? No: Little's test on the whole data set, p < 0.001, caused by partner contact areas.
2. Can you tell MAR from MNAR? Not with a test; we used a sensitivity analysis instead.
3. Why MICE and not the mean or the mode? Mixed variables, MAR, and it keeps the uncertainty.
4. Why is injury used in the imputation but not imputed for the analysis? Leaving the outcome out of the imputation model weakens the links with it; imputed outcomes add only noise (multiple imputation, then deletion).
5. Why is MICE wrong more often than the most common level? It draws values instead of always choosing the likeliest one, which keeps the spread.
6. How many imputations? 20. The rule of White et al. (2011), m about the percent of incomplete records, would give about 55; with 20 the odds ratios are already stable across all scenarios, so more sets would change little (a possible check).

## References
- van Buuren S (2018). Flexible Imputation of Missing Data, 2nd ed. Chapman and Hall/CRC.
- Little RJA (1988). A test of missing completely at random for multivariate data with missing values. JASA 83:1198-1202.
- Rubin DB (1987). Multiple Imputation for Nonresponse in Surveys. Wiley.
