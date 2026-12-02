# Step B conclusion, part 4: testing predictive mean matching on numeric variables

Status: done (2 December 2026). **Optional test.** No numeric predictor has a missing value, so nothing was filled in and no saved data changed. Notebook: `notebooks/step_b3_numeric_imputation_test.ipynb`. Code: `NumericImputer` in `src/imputation.py`, `src/06_numeric_imputation_test.py`. Tables: `reports/tables/06_*.csv`. Figure: `reports/figures/06_numeric_imputation.*`.

## Objective
Find out which imputation method suits the numeric predictors, using the methods taught in the course, in case the instructor asks for 5-10% missing values.

## What was done
| # | Step | What we did |
|---|---|---|
| 1 | Methods | Mean, linear regression, k-NN (k = 5), predictive mean matching (PMM, 5 donors). |
| 2 | Test | Hide 10% of the known values (174 records) of one numeric variable at a time; fill them; compare with the truth. 30 repeats, seeds 411 to 440. |
| 3 | Measures | Error (RMSE relative to the mean method); distribution distance (Kolmogorov-Smirnov, KS); share of imputed values that are whole numbers; share of imputed speeds equal to 0. |
| 4 | Inputs | The other numeric predictors (standardized) and the categorical predictors (0/1 columns). Injury is not used. |

Six variables: speed, model year, hour, month, ADS contact areas, partner contact areas.

## Definitions
- Predictive mean matching (PMM): predict the value by regression, find the k complete records with the closest predictions (the donors), and copy the real value of one donor at random.
- Root mean square error (RMSE): the typical size of a guess's error. Relative to the mean method, below 1 is better than guessing the average.
- Kolmogorov-Smirnov (KS) distance: the largest gap between the cumulative distributions of two sets of values; 0 means the same distribution.

## Results

### How PMM works on one record
**Observation:** For a record with true speed 5 mph, the regression predicts 15.05 mph. The 5 donors have predictions of about 15.0 mph but real speeds of 2, 12, 27, 14 and 15 mph. PMM filled in 12 mph.
**Conclusion:** The filled value is a real speed, and the spread of the donors shows how weak the prediction is.

### Comparison of the methods
**Observation:** There is a trade-off. Regression and k-NN guess closest where the other variables carry information (speed, partner contact areas). PMM guesses less closely but keeps the distribution, the whole numbers and the zero spike of speed.
**Statistical evidence:**
- Error relative to the mean: speed regression 0.67, k-NN 0.78, PMM 0.90; partner contact areas 0.57, 0.67, 0.76. For hour, month and model year no method beats the mean (regression 0.99 to 1.01, k-NN about 1.05 to 1.09, PMM 1.38 to 1.41).
- Distribution (KS): PMM 0.016 to 0.078, k-NN 0.107 to 0.273, regression 0.301 to 0.688, mean 0.540 to 0.944.
- Whole numbers: PMM 100% for every variable; k-NN 17% to 82%; regression 0% to 20%; mean 0%.
- Zero spike of speed: 50.2% of the true hidden speeds are 0. Imputed speeds equal to 0: PMM 50.5%, k-NN 44.1%, regression 20.0%, mean 0%.
**Conclusion:** PMM is the only method that keeps the distribution of every numeric variable. Its larger error is expected: when the other variables say almost nothing (hour, month, model year), a randomly chosen real value has twice the variance of the mean, so the error is about the square root of 2, 1.41 times larger. Regression and the mean flatten the variables and would weaken associations in a later model.

## Decisions
1. If numeric values ever need filling in, use **PMM**, because the numeric variables are model inputs and keeping their distribution matters more than the closest single guess.
2. Use regression only when the aim is the best single guess.
3. A single PMM draw hides the uncertainty of the fill-in. Several draws (multiple imputation) would be used, and models fitted on each.
4. Nothing is filled in now. No missing values are created unless the instructor asks.
5. In modelling, the imputer is refitted inside each cross-validation fold.

## Limitations
- Each variable was hidden on its own, completely at random. Real missingness depends on the company and other variables (step B), so recovery would be worse.
- The regression is linear and not tuned; PMM uses k = 5 and one draw.
- Only whole-number variables were tested.
- The test does not show how much a later model's results would change.
- PMM from the class notebook (`MICEData`) works on several variables in turn; this test fills one variable at a time.

## Likely oral questions
1. Why is PMM not used on our data? No numeric variable has a missing value; the missing ones are categories.
2. Why does PMM have a larger error than regression? It copies a random real value; a regression predicts the average, which is closer on average but flattens the data.
3. Why does that matter? Flattened variables lose their spread and spikes, and weaken associations with injury.
4. What is the zero spike? Half of the speeds are 0. Regression fills in 20% zeros and the mean 0%; PMM 50.5%.
5. What does KS distance measure? The largest gap between the cumulative distributions of the guessed and the true values.
6. What would you do if 5-10% had to be missing? Remove values at random from a copy with a fixed seed, fill them with PMM (several draws) and logistic regression for categories, and repeat the before and after check.

## References
- van Buuren S (2018). Flexible Imputation of Missing Data, 2nd ed. Chapman and Hall/CRC.
