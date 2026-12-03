# Step F conclusion: statistical models

Status: done (3 December 2026). Plan: `docs/planning/step_f_plan.md` (approved by the student, defaults taken: all three balancing methods, Youden's J threshold, five l1 ratios). Notebook: `notebooks/step_f_models.ipynb`. Code: `src/18_logistic.py` (base model and assumptions), `src/19_penalized.py` (Ridge, Lasso, Elastic Net on the training set), `src/20_balancing.py` (24 configurations in nested CV; `--summary` redoes only the summary), `src/model_tools.py` (pipelines, ROSE, threshold, metrics, corrected t-test). Tables: `reports/tables/18_*.csv`, `19_*.csv`, `20_*.csv`. Figures: `reports/figures/18_linearity.*`, `19_paths.*`, `20_comparison.*`. Data: training part of `data/processed/sgo_ads_features.csv` (1,372 records, 142 injuries); the test set was not used.

## Objective
Fit binary logistic regression with its assumptions checked and fixed, the three penalized versions with tuning, and balanced against imbalanced versions, without leakage (guideline section F).

## Definitions
- Log-odds: log(p / (1 - p)); logistic regression assumes each numeric input changes it along a straight line.
- Box-Tidwell test: adds x ln x to the model; a significant term means the straight line is wrong.
- Separation: a level in which every record has the same outcome; plain maximum likelihood then sends its coefficient to infinity.
- Firth's correction: a penalized likelihood that keeps estimates finite under separation and reduces small-sample bias.
- Cook's distance, DFBETAS: how much the fit, or one coefficient (in standard errors), changes when one record is left out.
- Hosmer-Lemeshow test: compares observed and expected injuries in 10 groups of predicted risk.
- Stukel's test: checks whether the logistic link is too light or too heavy in the tails.
- Ridge, Lasso, Elastic Net: logistic regression with a penalty on the squared coefficients (Ridge), their absolute values (Lasso, can set some to zero) or a mix (Elastic Net, mixing set by the l1 ratio).
- SMOTE-NC: makes synthetic minority records between near neighbours; numeric values are interpolated, categorical values taken from the neighbours. SMOTE-N: the same for data with only categorical features.
- ROSE: draws a new balanced sample by smoothed bootstrap (copies plus random noise on numeric values).
- Cost-sensitive learning: gives each injury record a larger weight in the likelihood instead of copying it.
- Youden's J: sensitivity + specificity - 1; the threshold that maximizes it treats both errors alike.
- Calibration intercept and slope: from regressing the outcome on the logit of the predicted probability; ideal 0 and 1. A slope below 1 means predictions too extreme (overfitting); a negative intercept means predicted risks too high.
- Brier score: mean squared difference between predicted probability and outcome (lower is better).
- Cohen's kappa: agreement between predicted and true classes beyond chance.

## Linearity of the log-odds
| Input | Test | Result |
|---|---|---|
| Total contact areas | linear against groups (0-1, 2, 3+) | LR 9.41, df 1, p = 0.002; AIC 808.1 against 800.7: **fails** |
| | Box-Tidwell | p = 0.088 |
| Vehicle age | linear against groups; Box-Tidwell | p = 0.97; 0.53 |
| Hour (sine) | spline with 3 df | p = 0.996 |
| ADS contact band | Box-Tidwell | p = 0.999 |

Injury shares by total contact areas: 10.8% (0-1), 9.0% (2), 29.3% (3+): a jump, not a line. **Fix:** contact areas enter every model as 3 bands. Box-Tidwell misses it because it tests one smooth curve. Consequence: the selected set is now fully categorical (relevant for SMOTE, below), and the selected model's nested-CV AUC rose from 0.716 (step E) to 0.733.

## Base model (selected set, training data)
Pseudo R2 0.151, LR test p < 0.001. Odds ratios (95% interval):
- Vulnerable road user 5.98 (2.04 to 17.5), heavy vehicle 0.25 (0.10 to 0.64), other/unknown 0.034 (0.004 to 0.30; one injury in 115), fixed object 0.23 (0.05 to 1.06), all against light vehicles.
- Parking 0.11 (0.015 to 0.85) against street/other; intersection 0.97, highway 2.59 (0.83 to 8.09).
- Zoox 0.29 (0.11 to 0.74), other companies 0.64, against Waymo.
- Night 1.74 (1.19 to 2.56).
- 3+ contact areas 6.57 (3.42 to 12.6), 0-1 areas 3.26 (0.99 to 10.8), against 2 areas.

**Against the EDA:** every link keeps its direction. Vulnerable road user 6.0 against 9.2 in step D (different reference: light vehicles are already above average). Parking 0.11 against 0.16. Night 1.74 against 1.91. 3+ areas 6.6 against 4.1 one at a time, so the effect is larger once crash partner is fixed (as in the step D Simpson check). Zoox matters only with the other features held fixed (confounding).

## Other assumptions
- Independence: one vehicle per crash, no repeated IDs (step B).
- Collinearity: GVIF^(1/(2 df)) at most 1.43.
- Separation: none in the selected set. In the all-features set, backing/parking has 0 injuries in 31 records: plain ML gives coefficient -22 (SE 36,137). Firth gives OR 0.14 (0.007 to 2.6); the all-features model is read with Firth's estimates. In the selected set, Firth and plain agree (vulnerable road user 5.90 against 5.98).
- Influence: max Cook's distance 0.11. The 4/n rule flags 72 records (56 injuries), so it is not useful with 10% injuries. Leaving out the top 1% (14 records, all injuries in small low-risk groups) creates separation, so single-record DFBETAS are used: only one record moves a coefficient by more than 1 SE, the single "other/unknown" injury. That estimate is not interpreted.
- Fit: Hosmer-Lemeshow 7.75, df 8, p = 0.46 (selected), 4.80, p = 0.78 (all); Stukel p = 0.076 and 0.12.
- Events per parameter: 11.8 (selected), 6.8 (all features): the all-features model is at risk of overfitting, which the calibration slope confirms (below).

## Penalized models (training set)
Tuned by 5-fold CV on log-loss: Ridge C = 0.070, Lasso C = 0.43, Elastic Net C = 0.13 with l1 ratio 0.25; none at the grid edge; CV log-loss 0.293 for all. Lasso sets 1 coefficient to zero at the best penalty (intersection) and 5 at the 1-SE penalty (intersection, ADS band, 0-1 areas, straight, turning). The largest standardized coefficients (Lasso, best penalty) are other/unknown partner -0.65 (one injury), parking -0.39, heavy vehicle -0.38, 3+ areas +0.37, vulnerable road user +0.33, Zoox -0.32 and night +0.26. Vulnerable road user and 3+ areas are the last to reach zero in the paths.

## Nested CV: 6 models x 4 versions (15 outer folds)
| Model | Version | AUC | Sens. | Spec. | Kappa | F1 | Brier | Calib. slope |
|---|---|---|---|---|---|---|---|---|
| Logistic, selected | imbalanced | 0.733 | 0.59 | 0.75 | 0.19 | 0.31 | 0.083 | 0.83 |
| Logistic, all | imbalanced | 0.746 | 0.61 | 0.73 | 0.18 | 0.31 | 0.083 | 0.75 |
| Logistic, PCA | imbalanced | 0.730 | 0.68 | 0.63 | 0.14 | 0.28 | 0.086 | 0.97 |
| Ridge | imbalanced | 0.743 | 0.60 | 0.73 | 0.18 | 0.30 | 0.083 | 1.04 |
| Lasso | imbalanced | 0.745 | 0.63 | 0.72 | 0.19 | 0.31 | 0.083 | 1.02 |
| Elastic Net | imbalanced | 0.745 | 0.64 | 0.72 | 0.19 | 0.32 | 0.083 | 1.02 |
| Logistic, all | SMOTE-NC | 0.730 | 0.78 | 0.52 | 0.11 | 0.26 | 0.133 | 0.52 |
| Logistic, all | ROSE | 0.739 | 0.67 | 0.67 | 0.17 | 0.30 | 0.201 | 0.64 |
| Logistic, all | cost-sensitive | 0.740 | 0.62 | 0.73 | 0.19 | 0.31 | 0.198 | 0.72 |

(All 24 rows: `reports/tables/20_summary.csv`.)

- **Balancing gives no gain.** No balanced version differs from its imbalanced one in AUC, kappa or F1 after Holm (18 comparisons per metric). SMOTE-NC raises sensitivity (+0.17, raw p = 0.02) and lowers specificity to about 0.52 and kappa by about 0.08 (raw p 0.008 to 0.045); none survives Holm.
- **Why:** the threshold is tuned. The imbalanced models choose a threshold near 0.12 and already reach sensitivity about 0.6. Class weights only move the threshold to about 0.53 with the same result.
- **Balancing biases the probabilities upwards.** The calibration intercept is -1.4 (SMOTE-NC) and -2.2 (ROSE, cost-sensitive) against about 0; the Brier score rises from 0.083 to 0.13 to 0.22.
- **Penalization fixes overfitting.** The calibration slope rises from 0.75 (plain, all features) to 1.02 to 1.04 (Ridge, Lasso, Elastic Net; Holm p = 0.031 to 0.032), with no loss of AUC.
- Elastic Net mostly chose l1 ratio 0.1, close to Ridge (Ridge itself is in the comparison).
- On the selected set (categorical only), SMOTE-NC became SMOTE-N and ROSE became random over-sampling.

## Decisions for step G
- Refit on the whole training set and score once on the test set: logistic regression (selected, all with Firth or as fitted, PCA), Ridge, Lasso, Elastic Net, each imbalanced and with the best-performing balancing method, as the guidelines ask for the comparison.
- Report sensitivity, specificity, kappa, ROC/AUC and F1, with the threshold chosen on the training data (Youden's J), not on the test set.
- Interpret the coefficients of the selected logistic model (most interpretable) and compare with Lasso.

## Limitations
- Associations among reported crashes, not causes; contact areas are partly a result of crash severity.
- Night does not replicate in the archive.
- Company is a fixed effect with 3 groups; a random-effects model is outside the course.
- With 142 training injuries, rare levels (other/unknown partner, parking, highway) have wide intervals.
- The threshold rule (Youden) weighs both errors alike; a different cost of missing an injury would give a different threshold.

## Likely oral questions
1. How did you check linearity of the log-odds? Box-Tidwell for each numeric input, the linear term against one dummy per value, and a spline for the hour; plus a plot of the empirical logit.
2. Why did Box-Tidwell pass but the grouped test fail? Box-Tidwell tests a smooth power curve; the contact-area pattern is a jump at 3 areas, which only the grouped test sees.
3. Why bands and not a spline for contact areas? 80% of records have 2 areas, so spline knots fall on the same value; bands are the natural form for a count with few values.
4. What is separation and what did you do? A level with only one outcome (backing/parking: 0 injuries in 31); its coefficient goes to infinity. Firth's correction gives finite estimates.
5. Why not the Cook's distance 4/n rule? It comes from linear regression; with 10% injuries it flags most injuries. DFBETAS show only one record moves any coefficient by more than 1 SE.
6. Why tune the threshold? At 0.5 an imbalanced model calls almost nothing an injury; the threshold must come from the training folds (Youden's J), never the test set.
7. Why did balancing not help? With a tuned threshold, re-weighting or re-sampling mostly moves the threshold. AUC is a ranking measure and does not depend on the class ratio.
8. Then why do SMOTE and ROSE exist? They help when a default threshold is used or a method cannot use weights; here they also bias probabilities upwards.
9. Why SMOTE-NC and not SMOTE? SMOTE interpolates and would create half a heavy vehicle; SMOTE-NC takes categorical values from neighbours. With only categorical features, SMOTE-N.
10. What does a calibration slope of 0.75 mean? Predictions are too extreme: the plain all-features model overfits (6.8 events per parameter). Penalization brings it to about 1.
11. Why log-loss to tune? It rewards correct probabilities, not only ranking; AUC was reported too.
12. Why nested CV? Tuning and threshold choice on the same folds that score would make the scores too optimistic.
13. Do the coefficients make sense? Yes: vulnerable road users and 3+ contact areas raise the odds, parking and heavy vehicles lower them, as in the EDA.
14. Is Zoox safer? No conclusion: Zoox has no link alone, only with other features fixed; reporting practice differs by company.
