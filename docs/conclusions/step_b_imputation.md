# Step B conclusion, part 3: imputation of the missing predictors

Status: done (2 December 2026), after the exploratory analysis (step C). Notebook: `notebooks/step_b2_imputation.ipynb`. Code: `src/imputation.py`, `src/05_imputation.py`. Tables: `reports/tables/05_*.csv`. Filled table: `data/processed/sgo_ads_imputed_current.csv`.

## Objective
Fill in the 17 missing predictor values with a suitable method, and show that the distributions stay very similar (course requirement).

## What was done
| # | Step | What we did | Why |
|---|---|---|---|
| 1 | Which cells | Within ODD 15, road type 1, vehicle movement 1. All categorical. | The numeric predictors have no missing values. |
| 2 | Methods | Most common value, k-NN (k = 5), logistic regression. | A baseline, a course method and a model-based method. |
| 3 | Comparison | Hide 10% of the known values, guess them, count correct guesses; 30 repeats, seeds 411 to 440. | 17 missing values cannot show which method is best. No value is removed from the saved data. |
| 4 | Fill in | Best method fitted on all known rows, applied to the 17 rows; flag columns `<variable>_imputed`. | Keeps a record of every filled value. |
| 5 | Check the distributions | Share of each category before and after. | Course requirement. |
| 6 | Sensitivity | Chi-square against injury without and with the filled values. | Shows whether filling in changes a conclusion. |
| 7 | Leakage | `fit` on training rows, `transform` on any rows. | Needed for cross-validation in step F. |

The injury outcome is never an input and is never filled in.

## Definitions
- Imputation: replacing a missing value with an estimate.
- k-NN imputation: take the most common category among the k most similar complete rows.
- Logistic regression imputation: predict the category from the other predictors with a fitted model.
- Share recovered: the share of hidden known values that a method guesses correctly.
- Leakage: information from evaluation data reaching the model. Here it is avoided by fitting the imputer on training rows only.

## Results

### Comparison of methods
**Observation:** Logistic regression recovers the most hidden values for both variables. The most common value is a reasonable guess for road type (most roads are streets) but poor for vehicle movement.
**Statistical evidence:** Share recovered, mean of 30 repeats (SD 2.6 to 3.7 points; 174 hidden values per repeat). Road type: most common value 68.3%, k-NN 69.2%, logistic 73.6%. Vehicle movement: 42.7%, 65.0%, 71.5%.
**Conclusion:** Logistic regression is used. k-NN, which the course also teaches, does not beat it. Even the best method is wrong about a quarter of the time.

### Values filled in
**Observation:** Road type of report 30270-15631 (Waymo): "Street". Vehicle movement of report 31101-14654 (Avride): "Proceeding Straight". All 15 Within ODD values: "Yes".
**Statistical evidence:** 17 values, 17 flags, 0 missing values left in these columns.
**Conclusion:** The two single values are ordinary guesses. The 15 Within ODD values are an assumption, because the companies hid the answer; only 2 of 1,729 known answers are "No".

### Distributions before and after
**Observation:** The shares of every category are practically unchanged.
**Statistical evidence:** The largest change of any category's share is 0.018 percentage points for road type, 0.038 for vehicle movement and 0.001 for Within ODD (for example "Street" 68.847% before, 68.865% after).
**Conclusion:** The distributions are very similar, as required. This is expected with 17 values among 1,744 records; the check says little about how good the guesses are, which the method comparison measures.

### Link with injury
**Observation:** Filling in changes neither association.
**Statistical evidence:** Road type: chi-square 15.129 (1,715 records) and 15.118 (1,716), Cramér's V 0.094 in both. Vehicle movement: 17.119 and 17.124, V 0.100 in both.
**Conclusion:** Leaving out the incomplete rows or filling them in gives the same answer.

## Decisions
1. **Method: logistic regression** (chosen by the comparison, not in advance; k-NN was the first idea).
2. **Within ODD:** filled with "Yes" and flagged, but still proposed as **not a predictor**. Student decides.
3. **Injury:** never filled in.
4. **Modelling:** the imputer is fitted again inside every cross-validation fold. The saved table was fitted on all rows and is only for description.
5. **No missing values were created.** If the instructor requires 5-10%, the comparison is repeated on a version with values removed at random, including numeric variables.

## Limitations
- Only 17 values were filled, so the before and after check cannot show much.
- The method comparison covers road type and vehicle movement. Within ODD could not be compared, because only 2 known answers are "No".
- The filled Within ODD values are an assumption.
- The logistic model uses all other predictors, including those that are themselves rare or related; it is not tuned.
- No numeric variable was filled, because none has a missing value, so k-NN and PMM for numbers were not needed.
- Only one filled version was created (no multiple imputation).

## Likely oral questions
1. Why not impute the mean? The variables are categorical.
2. Why not impute injury? It is the outcome. Filling it would invent what we study.
3. Why logistic regression? It recovered the most hidden values (74% and 72%), against 69% and 65% for k-NN and 68% and 43% for the most common value.
4. How can you compare methods with so few missing values? By hiding known values and counting correct guesses.
5. Do the distributions stay the same? Yes: no category share changes by more than 0.04 percentage points.
6. How do you avoid leakage? The imputer learns from training rows only, inside each fold.
7. Why are the Within ODD values filled with "Yes"? Almost every known answer is "Yes", and the companies hid the answers, so this is an assumption; the variable is not used.

## References
- van Buuren S (2018). Flexible Imputation of Missing Data, 2nd ed. Chapman and Hall/CRC.
