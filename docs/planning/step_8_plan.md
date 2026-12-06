# Step 8 guide: model evaluation and conclusion (guideline G), for the student to review

Nothing runs before approval. Replaces `step_g_plan.md` (old features, old numbers). Written before the test set is opened.

## Guideline G and where it is covered
| Guideline G item | What exists | Sub-step |
|---|---|---|
| Compare base, regularised and balanced models | done in 7.4 to 7.6 (training CV) | 8.4 (test set) |
| Models with all features, after selection, after dimension reduction | all candidates and Full: done (7.2, 7.4); **PCA and FAMD: only step 6i, other folds, no penalties** | 8.1 (gap) |
| Best linear model + Lasso + Ridge + Elastic Net, several metrics | CV metrics done (7.6) | 8.3, 8.4 |
| Metrics: sensitivity, specificity, kappa, ROC/AUC, F1 (not accuracy alone) | done in CV | 8.3 (test, with intervals) |
| Interpret the coefficients: logical, same as EDA? | odds ratios done (7.3) | 8.5 |
| Are the assumptions validated? | done (7.3), scattered | 8.5 (one table) |

## 8.0 Rules
1. The test set (344 records, 36 injured) is used once. Every setting (penalty, l1 ratio, threshold, components) is fixed on the training set and written to a table before any test record is scored. No re-tuning after the result; a change made after looking is reported as such.
2. The final model is the one fixed in 7.7: Ridge, imbalanced, Full set. The other models are scored on the test set to compare, not to choose a new final model.
3. Thresholds come from the training set (Youden's J on 5-fold out-of-fold probabilities).
4. With 36 injuries every test metric has a wide interval (sensitivity 0.60 is about 0.43 to 0.75). The nested CV (15 folds) stays the main basis for comparing models; the test set shows whether performance holds on unseen data.
5. Only statistical models (guideline F).

## 8.1 Fill the dimension-reduction gap (training CV, no test set)
- Guideline G wants "the best linear model (original, selection or reduction)" and the penalised models. Step 6i scored PCA and FAMD with a different baseline (0.695) and without penalties.
- **Done (`src/step8a_reduction.py`, tables `8a_*`).** Add to the 15 outer folds of 7.1 (5 folds x 3 repeats; same records, 5 imputed sets): logistic regression on the PCA components and on the FAMD components (number from parallel analysis, refitted in each training part), and Ridge on the same components. Table `8a_cv_reduction.csv`.
- Together with the existing rows: all candidates (21 columns, Firth where needed), selected (Full, 13 columns), PCA, FAMD.
- **Best linear model rule (written now):** among the plain logistic fits on all candidates, Full, PCA and FAMD, the lowest cross-validated log-loss; if the AUCs are within one SD of each other, the one with the fewest columns that has no separation problem.

## 8.2 Final fits on the whole training set (done: `src/step8_tools.py`, `src/step8b_fit.py`)
- Models: best linear model; Ridge, Lasso, Elastic Net on Full (imbalanced); the same three on all candidates; Ridge on PCA components; balanced versions (class weights, SMOTE-NC, ROSE) of the final Ridge.
- Each: tune on the whole training set by 5-fold CV on log-loss, threshold by Youden's J on out-of-fold predictions, all columns z-scored.
- Save C, l1 ratio, sampling ratio, threshold, components in `8a_settings.csv` before scoring.

## 8.3 Test-set scores (`src/step8b_test.py`)
| Metric | Interval |
|---|---|
| ROC AUC | DeLong 95% |
| Sensitivity, specificity | Wilson 95% |
| Kappa, F1, balanced accuracy, average precision, Brier, calibration slope | bootstrap of the test records, 2,000 samples, percentile 95% |
| Accuracy | shown, never used to choose |

Figures: ROC curves of the main models; calibration plot of the final model.

## 8.4 Comparisons
- AUC of every model against the final model: DeLong test for paired curves, Holm.
- Balanced against imbalanced versions: McNemar (exact if fewer than 25 discordant records), Holm.
- CV against test, one row per model: the test score next to the nested-CV mean and SD. A test score far below the CV range would mean overfitting or a bad split.

## 8.5 Interpretation (guideline G, last bullet)
- Final model: odds ratios per standard deviation (Ridge) next to the Firth odds ratios of 7.3; Lasso and Elastic Net coefficients for stability.
- For each feature: is the sign logical, and does it agree with the EDA (step 3) and the confirmatory tests (step 5)? Zoox is the case to explain (crude 1.16, adjusted 0.23: the same partner and road type). Night and vehicle age are weaker.
- One table of assumptions and whether they held: independence of records (Durbin-Watson fine, runs test not, a limitation), linearity of vehicle age (held), separation (failed, Firth), collinearity (held), influence (4 records move small cells), fit (held), events per column (10.9), imputation MAR (held in the sensitivity analysis).

## 8.6 Extra check on the archive file
- Same features for the 1,466 archive records, same settings and thresholds; labelled as an extra (different reporting rules, 2021 to 2025). Lower scores would not mean the model is wrong.

## 8.7 Report and records
- Results: one test table (final model, other penalties, best linear model, balanced Ridge), ROC figure if space allows; Conclusion with answers to the research question, assumptions and limitations; abstract completed.
- Notebook `10_step8_evaluation.ipynb`, conclusion `docs/conclusions/step_g_evaluation.md`, work log, numbers file; PDF rebuilt. Page cut after the content is final.

## Decisions for the student (recommendation first)
| # | Decision | Recommendation |
|---|---|---|
| 8.a | Run 8.1 (PCA and FAMD in the 5 x 3 folds of 7.1) | Yes: otherwise guideline G "after dimension reduction" is covered only by step 6i |
| 8.b | Scores of non-final models on the test set | Yes, as comparison only; the final model stays Ridge, imbalanced, Full |
| 8.c | Archive check | Yes, as an extra |
| 8.d | Balanced versions on the test set | Only for the final Ridge (3 versions), not for all 4 models |
