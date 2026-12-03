# Step F: statistical modelling plan

Written before any code, for the student to review. Guideline section F: seeded train/test
split, a cross-validation method, no data leakage; binary logistic regression with its
assumptions checked (linearity of the log-odds) and fixed if they fail; Ridge, Lasso and
Elastic Net with tuning; for an imbalanced outcome, SMOTE, ROSE or cost-sensitive learning,
balanced against imbalanced. Only statistical models, no machine learning.

## Rules carried over

1. **Plan first:** this file; nothing runs until the student approves it.
2. **Same split:** the `split` column from step E (seed 411, 80/20 stratified). The test set
   (344 records, 36 injuries) is **not touched in step F**; it is used once, in step G.
3. **Nested CV** for every comparison: the same 15 outer folds as step E (5 folds x 3
   repeats, seed 411); tuning (penalty, l1 ratio, threshold, resampling) happens only in the
   inner folds. Comparisons with the Nadeau-Bengio corrected t-test.
4. **No leakage:** scaling, reference levels, resampling and threshold choice are fitted
   inside each training fold. Resampling (SMOTE, ROSE) is applied **only** to training folds,
   never to the fold that is scored.
5. **Assumptions shown, not assumed**, and a fix applied if one fails (course requirement).

## Step 0. Decisions for the student

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 0.1 | Balancing methods | All three: SMOTE-NC, ROSE, cost-sensitive (class weights) | The guidelines name them; comparing them is the point. SMOTE-NC, not plain SMOTE, because most inputs are categorical (plain SMOTE would create "half a heavy vehicle") |
| 0.2 | Classification threshold | Chosen in the inner folds by Youden's J (sensitivity + specificity - 1) | The default 0.5 makes an imbalanced model call almost nothing an injury; Youden treats both error types alike. Alternative: maximize F1 |
| 0.3 | Night | Keep, with the archive warning | Selected by all three methods; leaving it out after seeing the archive would be a choice made after looking |
| 0.4 | Contact areas | Keep, and say they describe damage | They are recorded with the crash, not before it; fine for association, but they are partly a result of severity |
| 0.5 | Company | Fixed effect (3 groups) in every model | Confounder in step D; a random-effects model (GLMM) is outside the course |

## Step 1. Inputs (from step E)

| Set | Features | Columns | Events per parameter |
|---|---|---|---|
| Selected | crash partner, road group, night, total contact areas, company | 11 | 142 / 12 = 11.8 |
| All | the 10 candidates | 20 | 142 / 21 = 6.8 |
| PCA | 8 components, fitted in each fold | 8 | 15.8 |

Events per parameter below 10 (the all-features set) is a warning sign for unstable
coefficients; it is one reason penalized models are compared.

## Step 2. Base logistic regression and its assumptions (`src/18_logistic.py`)

Fitted with `statsmodels` (for standard errors and tests) on the whole training set, for
each input set.

| Assumption | Check | If it fails |
|---|---|---|
| Binary outcome, independent records | by design (one vehicle per crash, no repeated IDs, step B) | - |
| **Linearity of the log-odds** for numeric inputs (total contact areas; vehicle age, hour sine and ADS band in the all-features set) | Box-Tidwell test (x ln x term, on x + 1 because of zeros); a spline (3 knots) against the linear term by a likelihood-ratio test; plot of the empirical logit by band | Bands (dummies) or the spline term, chosen by AIC |
| No strong multicollinearity | GVIF^(1/(2 df)) below sqrt(5) (step E: at most 2.06) | drop or combine |
| No (quasi-)complete separation | check every level for 0 injuries or 0 non-injuries; "other/unknown" partner has 1 injury in 115 | Firth's penalized likelihood for that model, reported next to the plain fit |
| Enough events per parameter | 10 or more (see Step 1) | rely on the penalized models |
| No overly influential records | Cook's distance, leverage, deviance residuals; refit without records above 4/n and compare coefficients | report; do not delete without a reason |
| Fit | Hosmer-Lemeshow (10 groups) and the le Cessie-van Houwelingen test; calibration plot and slope in the CV | add the missing term |

Output: odds ratios with 95% intervals for the base model (selected set), and a comparison
with the step D odds ratios (vulnerable road user 9.2, parking 0.16, 2+ contact areas 4.5 to
4.9): do the coefficients agree with the EDA once the other features are held fixed?

## Step 3. Penalized models (`src/19_penalized.py`)

On the all-features set, standardized inside each fold:

| Model | Tuned in the inner folds |
|---|---|
| Ridge (L2) | lambda over 30 values on a log grid |
| Lasso (L1) | lambda, same grid |
| Elastic Net | lambda and l1 ratio (0.1, 0.25, 0.5, 0.75, 0.9) |

- Score for tuning: log-loss (it rewards good probabilities; AUC is shown too). Both the
  best lambda and the one-standard-error lambda are reported.
- Coefficient paths (coefficient against lambda) on the whole training set, one figure per
  model.
- If the best lambda sits at the edge of the grid, the grid is widened (as in step E).

## Step 4. Imbalanced outcome (`src/20_balancing.py`)

10.4% injuries. Four versions of each model:

| Version | How |
|---|---|
| Imbalanced | as fitted |
| SMOTE-NC | synthetic injury records between injured neighbours; categorical values taken from the neighbours (`imblearn` `SMOTENC`, k = 5); ratio tuned (0.5 or 1.0) |
| ROSE | smoothed bootstrap of both classes to 50:50 (`imblearn` `RandomOverSampler` with shrinkage, the Python form of ROSE); applied to numeric columns only, dummies copied unchanged |
| Cost-sensitive | class weights inversely proportional to class size, no resampling |

- Models: base logistic (best input set from Step 2), Ridge, Lasso, Elastic Net: 4 models x 4
  versions = 16 configurations, all in the same nested CV (resampling inside `imblearn`
  pipelines, so it never reaches the scored fold).
- Resampling shifts the intercept, so predicted probabilities are too high. Reported:
  calibration slope and intercept before and after; ranking measures (AUC) are not
  affected.

## Step 5. Metrics in the CV (full comparison of all models is step G)

- Threshold-free: AUC, average precision (PR-AUC), Brier score, calibration slope.
- At the threshold from the inner folds (decision 0.2): sensitivity, specificity, Cohen's
  kappa, F1, balanced accuracy. Accuracy shown but not used to choose.
- Comparisons: each balanced version against its imbalanced version, and each penalized
  model against the base model, with the corrected t-test; Holm over the comparisons.

## Step 6. Outputs and records

- Scripts `src/18_logistic.py`, `src/19_penalized.py`, `src/20_balancing.py`, shared pieces
  in `src/model_tools.py` (pipelines, threshold choice, metrics).
- Tables `reports/tables/18_*`, `19_*`, `20_*`; figures: linearity check, coefficient paths,
  calibration, CV metric comparison.
- Notebook `notebooks/step_f_models.ipynb` (Observation / Statistical evidence /
  Conclusion), conclusion `docs/conclusions/step_f_models.md` with oral questions.
- Report: about 0.8 page (methods paragraph, one table of odds ratios, one comparison table);
  the rest goes to step G. `numbers.md`, work log, checklist and READMEs updated; PDF
  rebuilt.

## What step G will do (not run now)

Refit every configuration on the whole training set, score it **once** on the test set
(sensitivity, specificity, kappa, ROC/AUC, F1), and compare all features, selected and PCA,
plus Lasso, Ridge and Elastic Net, balanced and imbalanced. The archive file is an optional
external check. Coefficients are read against the EDA.

## Questions for the student

1. Agree with decisions 0.1 to 0.5?
2. Threshold: Youden's J (recommended) or maximum F1?
3. Elastic Net grid of five l1 ratios: enough, or finer?
