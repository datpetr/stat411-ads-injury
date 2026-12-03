# Step E: feature engineering and dimension reduction plan

Written before any code, for the student to review. Guideline section E: create and
transform features, select them (filter, wrapper or embedded), add EDA on the new
features, apply PCA and t-SNE or UMAP with tuning, compare, and discuss them as model
inputs.

## Rules carried over

1. **Plan first:** this file; nothing runs until the student approves it.
2. **Tests on new features** follow the step D rules: parametric if assumptions hold, then
   resampling, rank tests only last; omnibus test before pairs; OR plus phi/V (nominal) or
   gamma/Somers' d (ordinal); Simpson's check by company for any new feature we keep.
3. **No leakage:** everything that learns from the data (grouping cut-offs chosen by
   counts, selection, scaling, PCA, UMAP) is fitted on the training set only.

## Step 0. Decisions for the student

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 0.1 | Drop `within_odd` | Drop | 1,742 Yes and 2 No after imputation: almost no variation, so it cannot explain anything |
| 0.2 | Weather | Drop | `n_weather` is 1 in 1,555 of 1,744 records; the weather columns do not say what the weather was in a usable way |
| 0.3 | Company as a predictor | Keep, as 3 groups: Waymo, Zoox, other | Step D showed company confounds contact areas and model year; leaving it out would bias those coefficients |
| 0.4 | The 28 unknown injuries | Leave out of modelling | A model cannot learn from an unknown label; step D showed the tests do not change |
| 0.5 | Final categorical list (at most 5) | Crash partner, road group, movement group, operator present, company group | Keeps the course limit once `within_odd` is dropped |

## Step 1. Train/test split (before anything learns from the data)

- 1,716 records with known injury status; stratified 80/20 split by injury, seed 411
  (about 1,373 train with 142 injuries, 343 test with 36).
- Saved as a column `split` so steps E, F and G use the same records.
- The test set is not looked at again until step G.

## Step 2. New features (`src/14_features.py`)

Each feature is linked to a finding from steps C and D.

| Feature | Definition | Reason |
|---|---|---|
| `stopped` | speed = 0 | 51.5% of records are at zero speed; a spike that a single slope cannot fit |
| `log_speed` | log(1 + speed) | Speed skew 2.4; the log reduces the pull of the few fast crashes |
| `vru` | partner is a vulnerable road user | OR 9.2, the strongest single link |
| `road_group` | street, intersection, parking (lot + garage), highway/other | 7 levels with 3 of 5 or fewer records; the 4-group version passed the expected-count rule |
| `movement_group` | stopped/parked, straight, turning, lane change (incl. passing, merging, entering), backing/parking manoeuvre, other | 14 levels, 6 with fewer than 15 records |
| `ads_areas_band`, `cp_areas_band` | 0, 1, 2+ contact areas (ordinal) | Trend tests p < 0.001; 2+ areas OR 4.5 to 4.9 |
| `total_areas` | ADS + partner contact areas | A single crash-severity proxy; checked for redundancy with the two bands |
| `no_partner_contact` | partner contact areas = 0 | 264 records, mostly object or unknown partner and faster |
| `night` | hour 20 to 5 | Hour as a linear term makes little sense; also try sine/cosine of hour |
| `vehicle_age` | incident year minus model year | Replaces model year; 92.6% are 2024 or later, so it is close to a "new car" flag |
| `operator_present` | none, in vehicle, remote | Operator type is missing for 1,463 records because no operator was there, not because data are lost |
| `company_group` | Waymo, Zoox, other | See 0.3 |

Groupings are fixed from category counts on the **training set** and then applied to the
test set. Levels with fewer than 10 training records are merged into "other".

## Step 3. EDA on the new features

- Injury rate per level with a Wilson 95% CI (one figure for all binary and grouped
  features).
- Chi-square or Fisher with OR and phi/V or gamma, as in step D; Welch t for
  `log_speed` and `vehicle_age`, with Levene and the large-sample rule first.
- Redundancy: Cramér's V matrix among the categorical features, Spearman among the
  numeric ones, and VIF on the full dummy design. Pairs with V or |rho| above 0.7, or VIF
  above 5, keep only one feature (the one with the stronger link to injury).
- Simpson's check by company for each new feature that passes.
- Box plots with jitter for `log_speed` and `vehicle_age` by injury.

All on the training set; the step C and D results on the full data are not repeated.

## Step 4. Feature selection (`src/15_selection.py`), three kinds

| Kind | Method | Kept if |
|---|---|---|
| Filter | Chi-square/Fisher p (Holm), Cramér's V, mutual information | Holm p < 0.05 or V at least 0.1 |
| Wrapper | Backward elimination on logistic regression by AIC, then by BIC | Stays in the final model |
| Embedded | L1 (Lasso) logistic, penalty chosen by 5-fold stratified CV on AUC; selection frequency over 500 bootstrap samples | Non-zero in at least 70% of bootstrap samples |

- The **selected set** is the features kept by at least two of the three methods, plus
  `company_group` as a fixed confounder.
- All three methods are run inside the training set only. A feature dropped by every
  method is reported, not silently removed.
- Comparison table: feature by method, with the reason for each final choice.

### Step 4b. Nested cross-validation (added by the student)

Choosing features and tuning the penalty on the same folds that measure performance makes
the result look better than it is. Nested CV keeps the two apart:

- **Outer loop:** 5-fold stratified CV on the training set, repeated 3 times (seeds 411 to
  413). Each outer test fold is used only to score.
- **Inner loop:** inside each outer training part, the whole procedure is repeated from
  scratch: filter, wrapper, Lasso with its penalty tuned by inner 5-fold CV, the
  two-of-three vote, and for PCA the number of components by parallel analysis.
- **Compared on the outer folds:** logistic regression with all features, with the
  selected features, with the PCA components, and the Lasso itself. Scores: AUC and
  average precision (better than accuracy with 10% injuries).
- **Stability:** how often each feature is selected across the 15 outer folds.
- The final selection used in step F is the one made on the whole training set; nested CV
  only measures how well the procedure works and how stable it is.

### Step 4c. More dimension-reduction methods (added by the student)

Code: `src/17_more_reduction.py`. Same 10 candidates, same outer folds as step 4b, so the
scores can be compared fold by fold with the corrected t-test.

| Method | How | Tuned inside the folds |
|---|---|---|
| FAMD | numeric features standardized; every level of a nominal feature as a 0/1 column, centred and divided by the square root of its share; then PCA | components by parallel analysis |
| LDA | linear discriminant on the standardized design; with 2 classes it gives one dimension | nothing; uses the outcome, so fitted on the training part of each fold only |
| Kernel PCA | RBF kernel on the standardized design | gamma (0.001, 0.003, 0.01, 0.05, 0.1) and components (2, 5, 10, 20, 40) by inner 5-fold CV on AUC (the first grid, 0.01 to 0.5 and 2 to 20, had its best at the edge) |

- Each method's output goes into an unpenalized logistic regression, scored by AUC and
  average precision on the outer folds, and compared with "all features" and PCA.
- Assumptions shown: LDA assumes normal inputs with the same covariance in both classes;
  checked with Box's M test (expected to fail with dummy inputs, so LDA is read as a
  projection, not as a model with valid probabilities).
- On the whole training set: FAMD variance and contributions, LDA coefficients, the best
  kernel setting, and one figure with the FAMD map, the LDA axis by injury and the kernel PCA
  map.

## Step 5. PCA (`src/16_dimension_reduction.py`)

- Input: the standardized training design (numeric features plus one-hot dummies,
  without the outcome).
- Report: scree plot, cumulative explained variance, loadings of the first components,
  PC1 against PC2 coloured by injury.
- Number of components: compare the 80% variance rule, the Kaiser rule (eigenvalue > 1)
  and parallel analysis; use parallel analysis if they disagree.
- Limitation stated: PCA on dummies is a rough tool for mixed data (FAMD is the proper
  method; mention as an alternative).

## Step 6. t-SNE and UMAP with tuning

| Method | Grid | Fixed |
|---|---|---|
| t-SNE | perplexity 5, 15, 30, 50 | seed 411, PCA start, 1,000 iterations |
| UMAP | n_neighbors 5, 15, 50 x min_dist 0.0, 0.1, 0.5 | seed 411, Euclidean on the scaled design |

- Choice of the best setting: trustworthiness (how well near neighbours are kept,
  `sklearn.manifold.trustworthiness`, k = 10) and silhouette by injury.
- Stability: repeat the best setting with 3 seeds; report whether the picture changes.
- Figures: a panel grid per method (one panel per setting), and one final PCA / t-SNE /
  UMAP comparison figure coloured by injury and by crash partner.

## Step 7. Can these be model inputs?

- **PCA:** yes. The components are fitted on the training set and applied to the test set,
  so they can be the "reduced dimensions" model in step G. The cost: coefficients are hard
  to interpret.
- **t-SNE:** no. It has no way to map new records, distances between clusters have no
  meaning, and it changes with the seed.
- **UMAP:** technically possible (`transform` exists), but it is stochastic, tuned for
  pictures and its axes have no meaning. Visualization only.
- Expected result to check: with a 10% injury rate and mostly categorical inputs, the
  injured records will not form their own cluster; the plots will mainly show crash
  partner and stopped/moving groups.

## Step 8. Outputs and records

- Scripts: `src/14_features.py`, `src/15_selection.py`, `src/16_dimension_reduction.py`;
  tables `reports/tables/14_*`, `15_*`, `16_*`; data `data/processed/sgo_ads_features.csv`
  with the `split` column.
- Notebook `notebooks/step_e_features.ipynb` in the Observation / Statistical evidence /
  Conclusion format; conclusion `docs/conclusions/step_e_features.md` with oral questions.
- Report: about 0.75 page (one selection table, one PCA/t-SNE/UMAP figure, short text);
  `numbers.md`, work log, checklist and README updated; PDF rebuilt.

## Questions for the student

1. Agree with decisions 0.1 to 0.5?
2. Selection rule "kept by at least two of three methods": acceptable, or prefer one
   method (for example Lasso only)?
3. Use both t-SNE and UMAP, or only one to save report space? (Recommended: both in the
   notebook, one comparison figure in the report.)
