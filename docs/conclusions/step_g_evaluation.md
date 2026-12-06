# Step 8 conclusion: model evaluation (guideline G)

Status: done (6 December 2026). Plan: [step_8_plan.md](../planning/step_8_plan.md). Notebook: `notebooks/10_step8_evaluation.ipynb`.
Code: `src/step8a_reduction.py`, `step8_tools.py`, `step8b_fit.py`, `step8c_test.py`, `step8d_compare.py`, `step8e_interpret.py`, `step8f_archive.py`. Tables: `reports/tables/8a_*` to `8f_*`.
Replaces the 3 December version (old features, old numbers).

## Objective
Compare all statistical models (base, regularised, balanced; all features, selected features, reduced dimensions) with several metrics on unseen data, interpret the coefficients against the EDA, and say which assumptions held.

## Definitions
- DeLong test: compares two AUCs computed on the same records.
- Wilson interval: confidence interval for a proportion (sensitivity, specificity), good for small counts.
- McNemar test: compares two sets of labels on the same records, using only the records they label differently.
- Youden's J threshold: the cut-off that maximises sensitivity + specificity - 1 on the training out-of-fold probabilities.
- Calibration slope: 1 means predicted risks have the right spread; below 1 they are too extreme.

## Rules kept
The test set was scored once, with settings fixed on the training set (`8b_settings.csv`). The final model (Ridge, imbalanced, Full set) was fixed in step 7. Other models were scored to compare, not to choose. Nothing was changed after looking.

## Results
| Part | Result |
|---|---|
| 8.1 Reduction (training CV, same 15 folds) | Full 0.703, All candidates 0.704, PCA 0.680 (5.8 components), FAMD 0.684 (7.5), Ridge on PCA 0.683, on FAMD 0.688; no difference from Full (Holm 1.0). Best plain linear model by log-loss: Full |
| 8.2 Final fits | Ridge Full: C 0.18, threshold 0.112, 31% of training records called injured; All candidates: thresholds 0.07 to 0.08, 63% to 65% called injured |
| 8.3 Test set (344 records, 36 injured), final model | AUC 0.658 (DeLong 0.562 to 0.754); sensitivity 0.50 (0.35 to 0.65), specificity 0.72 (0.67 to 0.77); kappa 0.12; F1 0.26; balanced accuracy 0.61; Brier 0.091; calibration slope 0.67 |
| Other models, test AUC | plain Full 0.659, Lasso 0.661, Elastic Net 0.661, All candidates 0.667 to 0.676 (sensitivity 0.86, specificity 0.32), PCA 0.622 and 0.624, FAMD 0.642 and 0.644, class weights 0.656, SMOTE-NC 0.661, ROSE 0.657 |
| 8.4 Comparisons | DeLong against the final model: no difference (Holm 1.0, raw 0.07 to 0.95). McNemar, balanced against imbalanced: class weights 28 against 0, SMOTE-NC 1 against 116, ROSE 27 against 3 (Holm < 0.001); only the operating point moves. CV against test: test AUC 0.8 to 1.4 SD below the CV mean, the CV mean inside every test interval |
| 8.5 Coefficients | all 13 columns have the same direction in Firth, Ridge, Lasso, Elastic Net; Ridge ORs near Firth (vulnerable road user 10.7, partner contact 2+ 3.3, ADS 2+ 2.8, parking lot 0.13). Signs logical and as in the EDA and step 5; notes for Zoox (crude 1.16, adjusted 0.23: confounding), road other (weak), night (exploratory), other/unknown partner (mixed group) |
| 8.5 Assumptions | held: linearity of vehicle age, collinearity, fit, leakage, test-set representativeness, step 5 test assumptions, MAR as far as testable; failed or partly: independence of records, separation (Firth), calibration of the plain fit (Ridge; test slope still 0.67); borderline: events per column (10.9) |
| 8.6 Archive file (1,299 complete records, 134 injured, no refitting) | final model AUC 0.707 (0.658 to 0.757), sensitivity 0.72, specificity 0.61, kappa 0.14, F1 0.28, slope 0.65; plain Full 0.703, Lasso 0.707, Elastic Net 0.708, All candidates 0.688 to 0.703, PCA 0.728 and 0.731, FAMD 0.718 and 0.725 |

## Conclusion
The final model ranks injury crashes above non-injury crashes about 66% of the time on the test set and about 70% to 71% in cross-validation and on the archive file; the lower test value is probably a small-sample dip (36 injuries). All statistical models, with all, selected or reduced features, penalised or not, balanced or not, are equivalent in AUC. Balancing and dimension reduction do not help; Ridge fixes overconfidence in training but the risks are still too extreme on new data (slope 0.65 to 0.67). The coefficients are logical and agree with the EDA. The model describes risk factors well but is a modest classifier (kappa about 0.1).

## Limitations
- 36 injuries in the test set: wide intervals, and the model order on the test set and the archive file differs (PCA and FAMD worse on one, better on the other), so those ranks mean nothing.
- Independence of records is violated (same company and period).
- Archive check leaves out 167 records with gaps (no imputation) and has other reporting rules.
- Parking lot has one injury; its estimate is uncertain.
- Predicted risks need recalibration before any use.

## Likely oral questions
1. Why did the test AUC fall to 0.66? 36 injuries give an interval of 0.56 to 0.75; the CV value lies inside, and the archive file (134 injuries) gives 0.71.
2. Why keep Ridge when Lasso on all candidates has a higher AUC? The final model was fixed before the test; the difference (0.018) is not significant (DeLong Holm 1.0).
3. Why can balancing change McNemar but not AUC? It moves the threshold, not the order of the risks.
4. Is Zoox safer? No: the crude odds ratio is 1.16 and becomes 0.23 only after fixing partner and road type (confounding).
5. Which assumptions failed? Independence of records, separation (fixed by Firth), calibration of the plain fit (fixed by the penalty).
