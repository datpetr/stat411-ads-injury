# Step G conclusion: model evaluation

Status: done (3 December 2026). Plan: `docs/planning/step_g_plan.md` (approved by the student, defaults taken: best linear model = logistic regression on the selected features, archive check yes, all-features logistic plain with Firth as a check, trim as needed). Notebook: `notebooks/step_g_evaluation.ipynb`. Code: `src/21_evaluation.py`, using `src/model_tools.py`. Tables: `reports/tables/21_*.csv`. Figure: `reports/figures/21_roc_calibration.*`. Data: the whole training part (1,372 records, 142 injuries) for the final fits; the test part (344 records, 36 injuries) scored once; the archive file (1,457 records, 139 injuries) as an extra check.

## Objective
Score every model of step F once on the held-out test set, compare the best linear model with Ridge, Lasso and Elastic Net on several metrics, interpret the coefficients against the EDA, and say which assumptions held (guideline section G).

## Definitions
- Test set: the 20% of records split off in step E before any feature work; never used for a choice.
- DeLong test: compares two AUCs measured on the same records, using the paired structure of the ROC curves; also gives the AUC interval.
- McNemar's test: compares two classifiers on the same records using only the records they label differently (discordant records); exact binomial version when there are fewer than 25.
- Wilson interval: a confidence interval for a proportion that stays inside 0 to 1 and works with small counts.
- Percentile bootstrap: resample the test records 2,000 times and take the 2.5% and 97.5% points of the score.
- External check: scoring the fitted models on data from a different source (here the archive file, 2021 to 2025, older reporting rules).

## Order of work (leakage control)
1. Each of the 24 configurations was tuned on the whole training set (5-fold CV on log-loss) and its threshold chosen by Youden's J on out-of-fold predictions.
2. The settings were saved to `21_final_settings.csv` **before** the test set was scored.
3. The test set was scored once; nothing was re-tuned after.

Final settings (best linear model): threshold 0.123, no penalty. Ridge C = 0.070, Lasso C = 0.43, Elastic Net C = 0.13 with l1 ratio 0.25 (same as step F). PCA kept 8 components (9 with SMOTE-NC). SMOTE-NC chose the ratio 0.5 everywhere.

## Test-set scores (imbalanced versions, plus the balanced versions of the best linear model)
| Model | Version | AUC (95% CI) | Sens. | Spec. | Kappa | F1 | Brier | Calib. slope |
|---|---|---|---|---|---|---|---|---|
| Logistic, selected | imbalanced | 0.687 (0.594 to 0.780) | 0.50 | 0.75 | 0.14 | 0.27 | 0.091 | 0.59 |
| Logistic, selected | SMOTE-N | 0.660 | 0.44 | 0.76 | 0.12 | 0.25 | 0.135 | 0.53 |
| Logistic, selected | ROSE | 0.687 | 0.53 | 0.72 | 0.14 | 0.27 | 0.226 | 0.64 |
| Logistic, selected | cost-sensitive | 0.670 | 0.50 | 0.75 | 0.14 | 0.27 | 0.218 | 0.59 |
| Logistic, all | imbalanced | 0.657 | 0.42 | 0.79 | 0.13 | 0.26 | 0.091 | 0.55 |
| Logistic, PCA | imbalanced | 0.623 | 0.47 | 0.69 | 0.08 | 0.23 | 0.092 | 0.53 |
| Ridge | imbalanced | 0.658 | 0.47 | 0.76 | 0.14 | 0.27 | 0.091 | 0.67 |
| Lasso | imbalanced | 0.660 | 0.44 | 0.76 | 0.13 | 0.26 | 0.091 | 0.65 |
| Elastic Net | imbalanced | 0.660 | 0.47 | 0.76 | 0.14 | 0.27 | 0.091 | 0.67 |

(All 24 rows with every interval: `reports/tables/21_test_metrics.csv`.)

- Sensitivity of the best linear model: 18 of 36 injuries, Wilson interval 0.34 to 0.66; specificity 0.70 to 0.79. With 36 test injuries every sensitivity interval is about 0.3 wide.
- **AUC:** no model beats the best linear model. DeLong differences -0.087 to 0.000, raw p 0.055 to 0.98, Holm p = 1.0 for all 23 comparisons.
- **Balanced against imbalanced (McNemar, Holm over 18):** SMOTE-NC on all features, PCA, Ridge, Lasso and Elastic Net, and ROSE on PCA, label records differently (Holm p < 0.001). With all features (plain, Ridge, Lasso, Elastic Net), SMOTE-NC trades specificity for sensitivity: 0.75 to 0.78 sensitivity, 0.36 to 0.38 specificity, kappa 0.04; ROSE on PCA does the same (0.78 and 0.36). SMOTE-NC on PCA lowers specificity to 0.56 with no gain in sensitivity (0.50, against 0.47). The other 12 balanced versions do not differ.
- **Calibration:** the imbalanced models have intercept about 0 (-0.03 to -0.06), so the average risk is right. Their slope is 0.53 to 0.67: predictions are too spread out on new data. Balanced models have intercept -1.4 to -2.3, so they overstate risk, as in the CV.
- **Accuracy** of the imbalanced models is 0.66 to 0.75, but a model that calls nothing an injury would get 0.90; accuracy is shown, not used.
- **Firth check:** the all-features model with Firth's estimates has test AUC 0.660 (0.564 to 0.756), against 0.657 plain. Separation did not change the predictions.

## CV against test
- Test AUC is below the CV mean for every configuration: the best linear model by 0.046; the all-features models by 0.08 to 0.10; PCA by 0.08 to 0.11.
- 19 of 24 test AUCs lie within 2 CV standard deviations of the CV mean. The 5 outside are PCA (imbalanced, SMOTE-NC, cost-sensitive) and imbalanced Lasso and Elastic Net (2.0 SD each).
- **Reading:** the drop is largest for the models with the most inputs, so part of it is overfitting the training set; part is the small test set (one random split, 36 injuries). The ranking from the CV (all features slightly ahead) does not hold on the test set, where the simplest model is ahead; neither difference is significant. This supports the choice of the selected model.

## External check on the archive file (extra)
1,457 of 1,494 archive records have the outcome and all features (139 injuries).
- Imbalanced models: AUC 0.677 to 0.702 (best linear model 0.685, 0.636 to 0.735), close to the test set.
- Sensitivity 0.61 to 0.68, specificity 0.61 to 0.70, kappa 0.12 to 0.15.
- Calibration intercept -0.45 to -0.78, slope 0.43 to 0.70: the archive has fewer injuries per crash than the current file (9.5% against 10.4%), and the models overstate them.
- So the ranking power carries over to other years and reporting rules; the probability level does not.

## Without the "Verified Not Engaged" records (`src/22_not_engaged.py`)
51 records (43 training, 8 test, 7 injuries) may have had a person driving. Each imbalanced model was refitted without them and scored on the 336 engaged test records:
- Test AUC changes by -0.011 to +0.005 (DeLong p 0.42 to 0.99).
- Selected-model odds ratios keep direction and size: vulnerable road user 6.0 to 6.2, 3+ areas 6.6 to 6.9, night 1.74 to 1.79, Zoox 0.29 to 0.29.
- Two p-values cross 0.05: parking 0.034 to 0.051 (OR 0.11 to 0.13) and fixed object 0.059 to 0.041. Intersection changes sign, but its OR stays about 1.0 (0.97 to 1.01).
- Conclusion: the not-engaged records do not drive the model results.

## Interpretation (best linear model, training set)
| Term (reference) | OR (95% CI) | Lasso OR per SD | Agrees with the EDA? |
|---|---|---|---|
| Vulnerable road user (light vehicle) | 5.98 (2.04 to 17.5) | 1.38 | yes: highest injury share (steps C and D) |
| Heavy vehicle | 0.25 (0.10 to 0.64) | 0.69 | yes: lower injury share |
| Other/unknown partner | 0.034 (0.004 to 0.30) | 0.52 | direction yes, size not read (1 injury) |
| Parking (street/other) | 0.11 (0.015 to 0.85) | 0.68 | yes: low speeds |
| Highway | 2.59 (0.83 to 8.09) | 1.07 | direction yes, not significant |
| Night | 1.74 (1.19 to 2.56) | 1.29 | yes in this file (1.91 in step D); not in the archive |
| 3+ contact areas (2 areas) | 6.57 (3.42 to 12.6) | 1.45 | yes, stronger once partner is fixed |
| Zoox (Waymo) | 0.29 (0.11 to 0.74) | 0.73 | only with other features fixed (confounding) |

Ridge, Lasso and Elastic Net give the same signs and the same order of size for every term; they also keep small effects for operator present (OR per SD 1.24), vehicle age (1.12) and backing/parking (0.73).

## Which assumptions held
| Assumption | Check | Held? |
|---|---|---|
| Independent records | one vehicle per crash, no repeated IDs (step B) | yes |
| Linear log-odds | Box-Tidwell, grouped LR test, spline | no for contact areas; fixed with 3 bands |
| No separation | counts by level | no for the all-features set (backing/parking); Firth used |
| No strong collinearity | GVIF^(1/(2 df)) | yes, at most 1.43 |
| No dominant records | DFBETAS | yes, except the single other/unknown injury |
| Fit | Hosmer-Lemeshow, Stukel | yes (p = 0.46, 0.08) |
| Enough events per parameter | about 10 or more | yes for selected (11.8), no for all (6.8): penalization needed |
| Calibration on new data | test calibration slope | no: 0.53 to 0.67 |
| LDA (step E) | Box's M, Shapiro | no; LDA read as a projection only |
| t-tests (step D) | normality through the CLT, Levene | yes with Welch |

## Answer to the research question
Reported injury in ADS crashes is linked mainly to the crash partner (vulnerable road users), the number of contact areas, the road type (parking lots lower) and, in this file, night. These links hold in the tests, the models and the penalized models. As a predictor, the best model ranks injury above non-injury crashes 69% of the time on new records (AUC 0.687) and 69% on the archive: useful for screening, not for deciding single cases. Balancing and penalization do not improve ranking; penalization improves calibration in the CV, balancing harms it.

## Limitations
- Associations among reported crashes, not causes; contact areas partly result from crash severity.
- One test split with 36 injuries: wide intervals; the CV is the main basis for comparison.
- Test calibration slope about 0.6: probabilities need recalibration before use.
- Archive has different rules and years; night does not replicate there.
- Reporting differs by company; company is a fixed effect.

## Likely oral questions
1. Why was the test set used only once? Any choice made after seeing it would make its score optimistic, just like tuning on the training folds.
2. How do you know nothing leaked? The split came first (step E), all tuning and thresholds used only training data, and the settings were saved before scoring.
3. Why is the test AUC lower than the CV AUC? Some overfitting (the drop is larger for more inputs) plus chance in one small split; 19 of 24 test AUCs are within 2 CV SDs.
4. Which model is best? The selected logistic model: highest test AUC, simplest, interpretable; no model differs significantly (DeLong, Holm).
5. Why DeLong and not just compare AUC intervals? The two AUCs come from the same records, so they are correlated; DeLong uses that pairing.
6. Why McNemar? It compares two classifiers on the same records using only the records they label differently.
7. Why is sensitivity only 0.50? The threshold is fixed from the training data; 18 of 36 test injuries found, interval 0.34 to 0.66. In the CV it was 0.59.
8. Why not report accuracy? Calling every crash "no injury" gives 0.90; kappa, F1, sensitivity and specificity show the real performance.
9. What does a calibration slope of 0.59 mean? Predicted risks are too extreme on new data; the order is right (AUC) but the probabilities would need shrinking.
10. Why did SMOTE-NC change so much on the test set? With all features it chose a low threshold (0.14) on synthetic data, so it labels most crashes as injuries: sensitivity 0.78, specificity 0.36.
11. What does the archive check show? The models rank archive crashes about as well (AUC about 0.69) but overstate risk there; reporting rules and years differ.
12. Is the odds ratio for vulnerable road users causal? No; it is an association among reported crashes, adjusted for the other features.
13. Why is Lasso's odds ratio smaller? It is per standard deviation of a 0/1 column and shrunk by the penalty; the sign and order match.
14. What would you do next? Recalibrate the probabilities, add more years, and try a random effect for company.
