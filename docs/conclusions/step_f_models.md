# Step 7 conclusion: statistical models (in progress: 7.1 to 7.4 done)

Status: setup, base logistic regression, its assumption and fit checks and the penalised models done (6 December 2026); balancing (7.5, 7.6) and the final comparison (7.7) to do. Plan: [step_7_plan.md](../planning/step_7_plan.md). Notebook: `notebooks/09_step7_models.ipynb`.
Code: `src/step7_tools.py`, `step7a_setup.py`, `step7b_logistic.py`, `step7b2_assumptions.py`, `step7b3_tests.py`, `step7b4_fit_check.py`. Tables: `reports/tables/7a_*`, `7b_*`. Figures: `reports/figures/step7_models/`.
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
| Terms left out | added to Full: movement p 0.034, operator 0.012, log speed 0.022, weather 0.060 (medians over 5 sets); after Holm over 10 terms none significant (0.12 to 0.42); interactions not significant |

Odds ratios (Firth, Full, pooled): vulnerable road user 11.1 (4.8 to 25.6), partner contact 2+ 3.5, ADS contact 2+ 3.2, heavy vehicle 0.33, other/unknown partner 0.10, Zoox 0.23 (crude 1.16: within the same partner and road type), night 1.43, vehicle age 1.18 per year.

## Conclusion
The Full model is adequate: significant overall, linear in vehicle age, finite after the Firth fix, no fit test rejects it and observed matches expected in every level. Its strength is modest (AUC 0.70 out of fold, R2 0.13 to 0.17). The input sets do not differ in prediction; ADS contact 2+ and night earn a place in-sample but not out of sample.

## Limitations
- 142 injuries; goodness-of-fit tests have low power.
- Separation in parking lot (1 injury) and fragile small cells (other/unknown partner).
- Speed, operator and movement carry a little information beyond the Full model (raw p 0.01 to 0.03, not significant after Holm); a possible small lack of fit.
- Firth predicts 3% too many injuries in total.

## Likely oral questions
1. Why Firth? One level (parking lot) has 1 injury in 125 records, so the plain fit diverges in some imputed sets.
2. Why bootstrap p-values for deviance and Pearson? With 238 patterns and small counts the chi-square approximation is not valid.
3. Why does the Wald test disagree with the LR test for parking lot? The Wald test is unreliable in sparse cells; the LR test is not.
4. Why is nested cross-validation needed? Without it the same folds select and score, and the AUC is optimistic.
5. Why keep night? It earns a place in-sample (LR p 0.017) but not out of sample; exploratory (step 5).
