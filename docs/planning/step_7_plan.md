# Step 7 guide: statistical modelling (guideline F), for the student to review

Nothing runs before approval. Replaces `step_f_plan.md` (old features). The old scripts `18` to `22` are not reused. Each sub-step ends with a result the student sees before the next one starts.

## Guideline F and where it is covered
| Guideline F item | Sub-steps |
|---|---|
| Setup: seeded split, CV, no leakage | 7.1 |
| Model selection: binary logistic regression, assumptions (linearity of log-odds), fix if they fail | 7.2, 7.3 |
| No machine learning algorithms | 7.0 (rule) |
| Regularization: Ridge, Lasso, Elastic Net with tuning | 7.4 |
| Imbalanced data: SMOTE, ROSE or cost-sensitive learning; balanced against imbalanced | 7.5, 7.6 |
| Comparison and answers | 7.7 |

## 7.0 Rules
- Only statistical models (logistic regression and its penalised forms). No trees, forests or boosting as models. Boruta (random forest) was used in step 6 only as a secondary check on selection; it did not change the selected set. The report says so, and it can be dropped on request.
- The test set (344 records, 36 injured) is not used here; it is scored once in step 8.

## 7.1 Setup: split, cross-validation, leakage
1. Split: the stratified 80/20 split of step 6 (seed 411): 1,372 training records (142 injured), 344 test records. Done.
2. Cross-validation: 5 folds x 3 repeats, seed 411, stratified by injury. Tuning uses inner 5-fold CV inside each outer training part (nested), so the outer score is not used for any choice.
3. Leakage rules, each checked in the code by fitting only on the training part of a fold:
   - imputation: already fitted on the training set without the outcome (step 6a), 5 sets, each run separately and then pooled;
   - scaling: z-score fitted on the training part of the fold;
   - penalty, l1 ratio, threshold, resampling: chosen in the inner folds;
   - SMOTE-NC and ROSE: applied to training parts only, never to the part that is scored;
   - LDA axis: refitted in each fold.
4. Input sets (all from the 7 selected features unless stated):

| Set | Columns | Events per column |
|---|---|---|
| Full | 13 | 10.9 |
| BIC | partner (4), company (2), partner contact 2+ (1) = 7 | 20 |
| No exploratory | Full without ADS contact 2+ and night = 11 | 12.9 |
| All candidates | 10 candidates, about 21 columns (penalised models only) | 6.8 |
| Full + LDA | Full and the LDA axis | retired in 7.7: the LDA axis is a linear mix of the same 13 columns, so adding it cannot add information; its one-axis model scored AUC 0.705 in step 6 (same as Full) |

Output: a table of folds and sets; a leakage checklist in the notebook.

## 7.2 Logistic regression, base fit (`statsmodels`, whole training set, imputed set 1, then 5 sets pooled)
1. Fit the Full set; odds ratios with 95% intervals; compare with the odds ratios of step 5 (do they agree once the other features are held fixed?).
2. Fit the other sets (BIC, No exploratory) for the same table.
3. Likelihood-ratio tests between nested sets (BIC inside No exploratory inside Full): do ADS contact 2+ and night earn their place?

## 7.3 Logistic regression, assumptions (guideline: check, then fix)
| Assumption | Check | If it fails |
|---|---|---|
| Binary outcome, independent records | by design (one vehicle per crash; clustering by company checked in step 5) | - |
| **Linearity of the log-odds** (vehicle age is the only numeric input) | Box-Tidwell (done: p 0.54), spline against linear term (likelihood-ratio test), empirical-logit plot by age band | bands or a spline term, chosen by AIC |
| No multicollinearity | GVIF (done: 1.19) | drop or combine |
| No (quasi-)complete separation | injured and not injured present in every level; small levels (partner "other/unknown") | Firth's penalised likelihood, shown next to the plain fit |
| Enough events per column | 10 or more (Full 10.9; All candidates 6.8) | penalised models (7.4) |
| No influential records | Cook's distance (done: 0.086), DFBETAS, refit without records above 4/n | report; no deletion without reason |
| Fit and calibration | Hosmer-Lemeshow, Stukel test, deviance and Pearson chi-square by covariate pattern (bootstrap p), calibration plot and slope in CV | add the missing term |
| Adequacy tests (added by the student) | Wald t-test of each coefficient (pooled over 5 sets), likelihood-ratio test of each column, likelihood-ratio and joint Wald test of the whole model against the intercept-only model, McFadden and Nagelkerke R-squared, AIC, BIC | report; a column that fails stays only if the selection of step 6 justifies it |

Output: assumption table, figures (empirical logit, calibration), a "fixed or not needed" line for each row.

## 7.4 Regularisation (Ridge, Lasso, Elastic Net)
1. Inputs: Full and All candidates; every column z-scored inside each training fold.
2. Tuning in inner folds: lambda on a log grid (30 values); Elastic Net also l1 ratio 0.1, 0.25, 0.5, 0.75, 0.9; score = log-loss (AUC reported too); best lambda and the one-standard-error lambda.
3. Widen the grid if the best value sits at its edge.
4. Coefficient paths on the whole training set (one figure per model); which columns Lasso sets to 0.
5. Compare with the plain logistic fit: does the penalty improve CV AUC, log-loss and calibration slope?

## 7.5 Imbalance: the four versions
10.3% of records are injured. Each model (logistic, Ridge, Lasso, Elastic Net) is run in four versions:
1. imbalanced (original data, class weights off);
2. cost-sensitive (class weights inversely proportional to class size);
3. SMOTE-NC (nominal-continuous variant, because the columns are 0/1 categories plus vehicle age), sampling ratio tuned inner;
4. ROSE (smoothed bootstrap), ratio tuned inner.
Threshold: 0.5 for the probability output; for labels, the threshold that maximises Youden's J, chosen in the inner folds (the default 0.5 would call almost nothing an injury).

## 7.6 Balanced against imbalanced (guideline: compare)
- Metrics per version, mean and SD over the 15 outer folds: AUC, average precision, sensitivity, specificity, balanced accuracy, kappa, F1, Brier score, calibration slope.
- Tests: AUC differences with the corrected resampled t-test (Nadeau-Bengio); McNemar for balanced against imbalanced labels; Holm over all pairs.
- Expectation to test: balancing moves the threshold and the calibration, not the ranking (AUC), and ruins the calibration of the probabilities.

## 7.7 Comparison and conclusion
Answers: (1) full set against BIC set of 3; (2) do ADS contact 2+ and night earn their place (No exploratory against Full); (3) does penalisation help; (4) does balancing help or only move the threshold; (5) does LDA add anything; (6) final choice of set, model and version for step 8, fixed before the test set is opened.

## Output files
Code `src/step7a_logistic.py` (7.2, 7.3), `step7b_penalized.py` (7.4), `step7c_balancing.py` (7.5, 7.6), shared `step7_tools.py`; tables `7a_*` to `7c_*`; figures in `reports/figures/step7_models/`; notebook `09_step7_models.ipynb`; conclusions `docs/conclusions/step_f_models.md`; work log; report Models section rewritten.

## Decisions for the student
| # | Decision | Recommendation |
|---|---|---|
| 1 | Input sets of 7.1 | the five sets |
| 2 | Balancing methods of 7.5 | all three against imbalanced |
| 3 | Threshold | Youden's J in the inner folds |
| 4 | Boruta | keep as a check, state it in the report |
| 5 | Order | 7.1 to 7.3 first, show, then 7.4 to 7.7 |
