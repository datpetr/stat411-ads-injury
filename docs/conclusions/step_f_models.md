# Step 7 conclusion: statistical models

Status: done (6 December 2026): setup, logistic regression with assumption and fit checks, penalised models, balancing, final comparison and choice. Step 8 (test set, once) is next. Plan: [step_7_plan.md](../planning/step_7_plan.md). Notebook: `notebooks/09_step7_models.ipynb`.
Code: `src/step7_tools.py`, `step7a_setup.py`, `step7b_logistic.py`, `step7b2_assumptions.py`, `step7b3_tests.py`, `step7b4_fit_check.py`, `step7f_interactions.py`. Tables: `reports/tables/7a_*`, `7b_*`. Figures: `reports/figures/step7_models/`.
Replaces the 3 December version (old features, old scripts `18` to `22`).

## Objective
Fit binary logistic regression on the 7 selected features with its assumptions checked and fixed, judge its adequacy and fit, and compare input sets, without leakage (guideline F). Only statistical models.

## Definitions
- Nested cross-validation: outer folds only score; every choice (penalty, threshold, resampling) is made in inner folds of the outer training part.
- Separation: a level (or a combination) with outcome all one value; plain maximum likelihood sends the coefficient to infinity. Firth's correction keeps it finite.
- Wald test: coefficient / SE. Likelihood-ratio (LR) test: twice the log-likelihood gain from a column or term.
- Covariate pattern: one distinct combination of the inputs (238 in the training set).

## What was done and found
| Step | Result |
|---|---|
| 7.1 Setup (7a) | stratified 80/20 split, seed 411; 15 outer folds (5 x 3), 274 or 275 scored records and 28 or 29 injuries each (10.2% to 10.5%); 5 imputed sets share records and folds. 9 leakage checks run in code, all passed (no overlap, each record scored 3 times, scaling and reference levels from the training part, SMOTE-NC changes the training part only 1,097 to 1,968, test IDs disjoint); 2 hold by construction (imputation without outcome, test set unused) |
| Input sets | Full 13 columns (10.9 injuries per column), Full + LDA axis 14 (10.1), No exploratory 11 (12.9), BIC 7 (20.3), All candidates 21 (6.8, penalised models only) |
| 7.2 Sets compared | CV AUC (average of 5 imputed sets): Full 0.703, No exploratory 0.682, BIC 0.679; corrected t-test: no difference (Holm p 0.30); calibration slope 0.79, 0.80, 0.88. In-sample Firth LR tests: dropping ADS contact 2+ p 0.003, night p 0.017, vehicle age p 0.003, road group p 0.0001 |
| 7.3 Separation | parking lot has 1 injury in 125; the plain fit diverges in 2 of 5 sets (OR 0.00); Firth: OR 0.09 (0.01 to 1.27). All ORs use Firth |
| Linearity (vehicle age) | Box-Tidwell p 0.54, spline p 0.84, age bands p 0.81: linear, no fix |
| Influence | largest Cook's distance 0.05; 4 injured records with DFBETAS above 0.5; without them other/unknown partner OR 0.12 to 0.03 and parking lot 0.12 to 0.05 (small cells fragile, direction holds) |
| Coefficient tests | Wald t pooled over 5 sets and LR per column: vulnerable road user, heavy vehicle, other/unknown partner, Zoox, ADS 2+, partner 2+, vehicle age significant; night Wald p 0.095, LR p 0.017; parking lot Wald 0.074 but LR < 0.001 (sparse cell, trust the LR) |
| Whole model | LR vs intercept-only 145.1 on 13 df (p < 0.001); joint Wald 89.6; McFadden R2 0.13, Nagelkerke 0.17; AIC 822, BIC 895 |
| Goodness of fit | deviance 171.3 on 224 df (bootstrap p 0.38), Pearson 191.7 (0.45), Hosmer-Lemeshow p 0.72, Stukel p 0.37; none rejects (238 patterns, many small cells, so bootstrap p-values are used; power is low with 142 events) |
| Fit by level | observed against expected injuries (out of fold) within 1 SE in all 23 levels; total predicted 146.5 against 142 observed (+3%, Firth bias); 12 of 238 patterns have \|Pearson residual\| above 2 (5%, chance level); in-sample AUC 0.73, out of fold 0.70 |
| 7.4 Penalised models (`step7c_penalized.py`) | nested CV (15 outer folds, inner 5-fold on log-loss, 25 values of C, Elastic Net l1 ratio 0.1 to 0.9, columns z-scored inside the training part, 5 imputed sets run separately and averaged). AUC 0.703 to 0.707 for Ridge, Lasso, Elastic Net on Full and on All candidates against 0.703 and 0.704 unpenalised: no difference (Holm p 1.0, raw p 0.48 to 0.94). Log-loss 0.306 to 0.300 (Full), 0.309 to 0.301 (All), raw p 0.24 to 0.30. **Calibration slope 0.78 and 0.71 unpenalised, 0.95 to 1.02 penalised.** One-SE rule over-shrinks (slope 1.2 to 1.6, Lasso AUC 0.69 to 0.70); best rule used. Lasso keeps 12.3 of 13 Full columns (each in at least 75% of runs); All candidates adds nothing (weather, movement, operator kept in 43% to 99% of runs, small coefficients); Elastic Net picks l1 ratio 0.1 (like Ridge); 1.3% of runs at the edge of the C grid. Backing/parking (0 injuries in 29) has a coefficient that does not level off in the plain fit; the penalty keeps it finite |
| 7.5 and 7.6 Balancing (`step7d_balancing.py`) | 4 models x 4 versions (imbalanced, class weights, SMOTE-NC, ROSE) on Full, nested CV; inner folds choose C, l1 ratio, sampling ratio by AUC and the label threshold by Youden's J; resampling in training parts only. AUC 0.697 to 0.704 for all 16 fits, no balanced version differs from the imbalanced one (Holm p 1.0). Brier 0.086 imbalanced, 0.098 to 0.102 SMOTE-NC, 0.12 to 0.13 ROSE, 0.21 class weights: balancing inflates the risks. At the default threshold 0.5 the imbalanced fit calls almost nothing an injury (sensitivity 0.06 to 0.11, specificity 0.99); with the Youden threshold all versions give balanced accuracy 0.61 to 0.63, kappa 0.09 to 0.12, F1 0.24 to 0.26 (SMOTE-NC: sensitivity 0.72 to 0.76, specificity 0.49 to 0.52; ROSE: 0.57 to 0.62 and 0.62 to 0.66; Youden calls 36% to 53% of records injured). McNemar (set 1, first repeat) is significant after Holm for 8 of 12 pairs, but the versions sit at different operating points. Chosen sampling ratios were low (SMOTE-NC about 0.27, ROSE about 0.46) |
| 7.7 Interactions (`step7f_interactions.py`) | the 21 pairs of the 7 Full features; each pair tested by a Firth LR test on the training set (5 imputed sets, median p, Holm over 21 pairs). 5 pairs have raw p < 0.05 (partner x vehicle age 0.009, road x vehicle age 0.012, company x vehicle age 0.028, partner contact 2+ x vehicle age 0.036, partner contact 2+ x night 0.043); none survives Holm (smallest adjusted p 0.20). Ridge nested CV AUC: main effects 0.7055, main + the 5 pairs 0.7121 (corrected t-test p 0.33), main + all 21 pairs 0.7037 (p 0.80). Main effects only is kept; 142 injuries cannot support the extra terms. Tables: `7f_interaction_tests.csv`, `7f_interaction_cv.csv` |
| Terms left out | added to Full: movement p 0.034, operator 0.012, log speed 0.022, weather 0.060 (medians over 5 sets); after Holm over 10 terms none significant (0.12 to 0.42); interactions not significant |

Odds ratios (Firth, Full, pooled): vulnerable road user 11.1 (4.8 to 25.6), partner contact 2+ 3.5, ADS contact 2+ 3.2, heavy vehicle 0.33, other/unknown partner 0.10, Zoox 0.23 (crude 1.16: within the same partner and road type), night 1.43, vehicle age 1.18 per year.

## Conclusion
The Full model is adequate: significant overall, linear in vehicle age, finite after the Firth fix, no fit test rejects it and observed matches expected in every level. Its strength is modest (AUC 0.70 out of fold, R2 0.13 to 0.17). The input sets do not differ in prediction; ADS contact 2+ and night earn a place in-sample but not out of sample.

**7.7 Answers** (table `7e_comparison.csv`): (1) Full against BIC set of 3: AUC 0.703 against 0.679, not significant (Holm 0.30); Full is kept because the likelihood-ratio tests favour its extra columns and the AUC is not worse. (2) ADS contact 2+ and night: in-sample LR p 0.003 and 0.017, but without them AUC 0.682 (not significant, Holm 0.30); they stay as the step 6 decision, night as exploratory. (3) Penalisation: no AUC gain, calibration slope 0.78 to 0.99, log-loss 0.306 to 0.300. (4) Balancing: no AUC gain, worse Brier, only moves the threshold. (5) LDA: its axis is a linear mix of the same 13 columns, so adding it cannot add information; the one-axis model gave AUC 0.705 in step 6, the same as Full. (6) Choice below.
**Final model (fixed before the test set is opened, `7e_final_choice.csv`):** Ridge, imbalanced, Full set (13 columns). Rule: among the Full-set penalised models in the imbalanced version, lowest cross-validated log-loss, ties within 0.0005 to Ridge. Ridge, Elastic Net and Lasso were all within 0.0005 (0.3002, 0.3003, 0.3006); Ridge has AUC 0.705, Brier 0.085 and calibration slope 0.99. In step 8 it is refitted on the whole training set (all columns z-scored, penalty by 5-fold CV on log-loss), the threshold is Youden's J on the 5-fold out-of-fold training probabilities, and the test set is scored once. Class weights, SMOTE-NC and ROSE are reported as compared but not used.

## Limitations
- Interactions: 5 of 21 pairs have raw p < 0.05 but none holds after Holm; the test of pairs picked at raw p < 0.05 uses the same training data (slightly favourable), and still adds nothing (AUC +0.007, p 0.33). Firth LR statistics can be slightly negative (penalty term); treated as p = 1.
- 142 injuries; goodness-of-fit tests have low power.
- Separation in parking lot (1 injury) and fragile small cells (other/unknown partner).
- Speed, operator and movement carry a little information beyond the Full model (raw p 0.01 to 0.03, not significant after Holm); a possible small lack of fit.
- Firth predicts 3% too many injuries in total.
- At the best threshold the classifier is weak (sensitivity about 0.63, specificity about 0.59, kappa about 0.1, Youden calls about 45% of records injured).
- 7.5 tuned on inner AUC (7.4 on log-loss), so Ridge over-shrinks there (slope 1.28); McNemar uses one imputed set and the first repeat.

## Likely oral questions
1. Why Firth? One level (parking lot) has 1 injury in 125 records, so the plain fit diverges in some imputed sets.
2. Why bootstrap p-values for deviance and Pearson? With 238 patterns and small counts the chi-square approximation is not valid.
3. Why does the Wald test disagree with the LR test for parking lot? The Wald test is unreliable in sparse cells; the LR test is not.
4. Why is nested cross-validation needed? Without it the same folds select and score, and the AUC is optimistic.
5. Why keep night? It earns a place in-sample (LR p 0.017) but not out of sample; exploratory (step 5).
