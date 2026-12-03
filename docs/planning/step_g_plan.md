# Step G: model evaluation and conclusion plan

Written before the test set is opened, for the student to review. Guideline section G:
compare all models (base, regularized, balanced) with all features, selected features and
reduced dimensions; compare the best linear model with Lasso, Ridge and Elastic Net using
several metrics (for imbalanced data: sensitivity, specificity, kappa, ROC/AUC, F1, not
accuracy alone); interpret the coefficients against the EDA; say which assumptions held.

## Rules

1. **The test set is used once.** Every choice (models, penalties, thresholds, balancing
   ratio) is fixed on the training set before any test record is scored. Nothing is
   re-tuned after seeing test results; if something has to change, it is reported as a
   change made after looking.
2. **Thresholds come from the training set:** Youden's J on 5-fold out-of-fold predictions
   of the whole training set (as in the inner folds of step F).
3. **The test set is small:** 344 records, 36 injuries. A sensitivity of 0.60 has a 95%
   interval of about 0.44 to 0.75. The nested CV of step F (15 folds) stays the main basis
   for *comparing* models; the test set shows whether performance *holds* on unseen data.
4. Records as before: plan first, numbers traced in `numbers.md`.

## Step 0. Decisions for the student

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 0.1 | "Best linear model" for the main comparison | **Logistic regression, selected features**, with all features and PCA shown next to it | Nested-CV AUC: all 0.746, selected 0.733, PCA 0.730, differences not significant (step E). The selected model is the simplest (12 columns, 11.8 events per parameter), has no separation and is calibrated better (slope 0.83 against 0.75). Alternative: choose by AUC alone (all features) |
| 0.2 | Balancing in the final comparison | All four versions of every model (24 rows in the full table); the report shows imbalanced versions plus the three balanced versions of the best linear model | The guidelines ask for balanced against imbalanced; 24 rows do not fit in the report |
| 0.3 | External check on the archive file | **Yes**, as an extra, clearly labelled | 1,466 independent records; but reporting rules differ, so lower scores would not mean the model is wrong |
| 0.4 | All-features logistic regression on the test set | Plain fit (as in the CV), Firth fit shown as a check | Keeps the test comparable with the CV; backing/parking has no injury in training |

## Step 1. Final fits on the whole training set (`src/21_evaluation.py`)

For each of the 24 configurations of step F (logistic on selected / all / PCA; Ridge,
Lasso, Elastic Net on all features; each imbalanced, SMOTE-NC, ROSE, cost-sensitive):
- tune on the whole training set with 5-fold CV on log-loss (penalty, l1 ratio, SMOTE
  ratio), as in step F;
- choose the threshold by Youden's J on out-of-fold predictions;
- save the fitted settings (C, l1 ratio, ratio, threshold, PCA components) **before**
  scoring the test set.

## Step 2. Test-set scores

| Metric | Interval |
|---|---|
| ROC AUC | DeLong 95% interval |
| Sensitivity, specificity | Wilson 95% interval |
| Cohen's kappa, F1, balanced accuracy, average precision | bootstrap of the test set, 2,000 samples, percentile 95% interval |
| Brier score, calibration intercept and slope | bootstrap as above |
| Accuracy | shown, not used to choose |

Figures: ROC curves of the six imbalanced models; calibration plot of the best linear
model, imbalanced and balanced.

## Step 3. Test-set comparisons

- AUC of each model against the best linear model: DeLong test for paired ROC curves, Holm
  over the comparisons.
- Classifications of the balanced against the imbalanced version: McNemar's test on the
  records they label differently (exact version when fewer than 25 discordant records),
  Holm.
- **CV against test:** for each configuration, the test score next to the nested-CV mean
  and SD. A test score far below the CV range would point to overfitting or a split
  problem.

## Step 4. Interpretation

- Odds ratios with 95% intervals of the best linear model (refit on the whole training set,
  from `18_odds_ratios.csv`), next to the Lasso and Elastic Net coefficients
  (`19_coefficients.csv`), converted to odds ratios per standard deviation.
- For each coefficient: is it logical, and does it agree with the EDA and the step D tests?
  (vulnerable road user, parking, contact areas, night, heavy vehicle, Zoox as a
  confounder).
- One table of the assumptions and whether they held: linearity (failed for contact
  areas, fixed), separation (all-features set, Firth), collinearity, influence, fit,
  independence, events per parameter; plus the LDA and t-test assumptions from steps D and
  E.

## Step 5. External check on the archive file (decision 0.3)

- Build the same features for the archive records (same groupings; levels not seen in
  training mapped to "other").
- Score the six imbalanced models and the best linear model's balanced versions with the
  settings and thresholds from Step 1; same metrics.
- Labelled as an extra: different reporting rules, 2021 to 2025.

## Step 6. Report, conclusion and abstract

- **Trim first:** the report is 8 pages, and the references take half of page 8. Step G
  needs about 0.6 page, the conclusion about 0.3. Candidates to move to the notebooks
  (the student chooses):
  - Fig. 2 (injury rate by circumstance), whose numbers are already in Tables III and IV;
  - the t-SNE/UMAP figure (Fig. 3), kept as one sentence plus trustworthiness numbers;
  - shorter step E and F paragraphs (Table V could shrink to the five selected features).
- **Results, Models and Evaluation:** one test-set table (best linear model, Ridge, Lasso,
  Elastic Net, all-features and PCA logistic; plus the best linear model balanced) and the
  ROC figure if space allows.
- **Conclusion:** the answers to the research question, the model results, which
  assumptions held, and the limitations.
- **Abstract** completed. AI-use section checked.
- Notebook `notebooks/step_g_evaluation.ipynb`, conclusion
  `docs/conclusions/step_g_evaluation.md` with oral questions, `numbers.md`, work log,
  checklist and READMEs updated; PDF rebuilt.

## Questions for the student

1. Best linear model: selected features (recommended) or all features (highest AUC)?
2. External check on the archive: yes or no?
3. Which of the trim candidates may move out of the report?
