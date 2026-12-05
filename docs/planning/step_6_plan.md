# Step 6: features, scaling, selection (filter and wrapper), dimension reduction

Written 5 December 2026 for the student to review; nothing runs before approval. Replaces
[step_e_plan.md](step_e_plan.md) (2-3 Dec, data before the gaps). Data: the MICE-imputed
data (step 4), 1,716 records with known injury.

## What the course guideline asks (section E)
1. Feature creation / transformation and selection (**filter, wrapper** or embedded).
2. Several EDA steps after creating features.
3. PCA, and t-SNE or UMAP for visualization, with hyperparameter tuning; compare them;
   discuss whether they are plausible as model features.
And from section F: train/test split with a seed, cross-validation, **no data leakage**.

Student's choice (5 Dec): **scaling, filter and wrapper**. Embedded selection comes for free
in step 7 (Lasso and Elastic Net set coefficients to 0), so it is compared there, not run twice.

## Step 0. Rules
- Plan first; the student approves.
- **No leakage:** everything that learns from data (imputation, cut-offs, scaling, selection,
  PCA) is fitted on the training set only and then applied to the test set.
- Tests on new features follow the step 5 rules (assumptions shown, parametric -> resampling
  -> rank; omnibus before pairs; OR with phi/V or gamma).

## Step 1. Split and imputation without leakage
- Stratified 80/20 split by injury, seed 411: about 1,373 training records (142 injured),
  343 test (36). Saved as a column `split`; the test set is not looked at until step 8.
- MICE is refitted **on the training records only, without injury as a predictor**; the test
  records are filled with the models fitted on the training records. (Step 4 used all records
  and injury, which is right for the tests but would leak into a prediction model.)

## Step 2. New features (each from an EDA or step 5 result)
| Feature | Definition | From |
|---|---|---|
| `vru` | partner is a vulnerable road user | C2: OR 6.9, strongest link |
| `partner_group` | light vehicle, heavy vehicle, fixed object/animal, vulnerable road user, other/unknown | C2 |
| `road_group` | street, intersection, parking lot, other | C2: parking lot OR 0.06; ANOVA Q8 |
| `ads_2plus`, `cp_2plus` | 2 or more contact areas | C2 trend; step 4d OR 2.8 and 4.4 |
| `night` | hour 21 to 2 | C2: 14.6% vs 9.0% (validated in step 5) |
| `hour_sin`, `hour_cos` | hour on a circle | hour is circular; alternative to the night flag |
| `old_vehicle` / `vehicle_age` | model year 2023 or older / crash year - model year (minus 1 set to 0) | C2 trend |
| `stopped` | speed = 0 | half the records; speed has a spike at 0 |
| `log_speed` | log(1 + speed) | skew 2.4 |
| `operator_present` | yes / no | C3: effect within company |
| `company_group` | Waymo, Zoox, other | C3: confounder of operator; fixed in every model |
Drop candidates from the EDA (weather, movement, raw speed) go into the selection like the
others, so dropping them is decided by evidence. Course limit: at most 5 categorical
variables in the final model.

## Step 3. EDA on the new features (training set)
- Injury share per level with Wilson 95% interval; chi-square / Fisher with OR and phi or V.
- `log_speed`, `vehicle_age`: box plot beside histogram by injury; Welch t after the checks.
- Redundancy: Cramér's V / Spearman matrix of the new features; generalized VIF.
  Pairs above 0.7 (V or |rho|) or GVIF^(1/(2df)) above 2.2 keep one feature (the stronger link).

## Step 4. Scaling
| Variable type | Scaling | Why |
|---|---|---|
| numeric (`log_speed`, `vehicle_age`, contact counts, `hour_sin/cos`) | standardize: z = (x - mean_train) / SD_train | Ridge, Lasso, Elastic Net, PCA, t-SNE and UMAP depend on the scale; a coefficient becomes "per SD" |
| 0/1 dummies | kept 0/1 (main); standardized as a sensitivity check | a dummy's coefficient stays "yes against no"; penalties treat rare dummies differently when scaled |
| skewed numbers | log before z (speed); robust scaling (median / IQR) compared | speed has median 0 and IQR 9, so z-scores are pulled by the few fast crashes |
- Mean and SD come from the training set only; the test set uses the same numbers.
- Shown: means and SDs before and after on training and test (test means near 0, not exactly 0).
- Unscaled logistic regression gives the same fit; scaling changes only the coefficient units, which is stated.

## Step 5. Filter selection
Each feature judged alone, on the training set:
| Measure | Use |
|---|---|
| chi-square / Fisher p (Holm), Cramér's V or phi | link with injury, categorical features |
| Welch t / point-biserial r | numeric features |
| mutual information | any type, no linearity assumed |
| redundancy (Step 3) | of two near-copies keep one |
Kept if Holm p < 0.05 or V at least 0.1, and not redundant. Weakness stated: a filter ignores
the other features (a confounded feature such as operator can be dropped wrongly), so
`company_group` stays as a fixed adjustment.

## Step 6. Wrapper selection
Features judged inside a logistic model, on the training set:
| Method | How |
|---|---|
| backward elimination by AIC | start with all candidates; drop the feature whose removal lowers AIC most; stop when none does |
| the same by BIC | stricter (penalty log n), gives a smaller set |
| recursive feature elimination with CV (RFECV) | drop the weakest feature step by step; the number of features chosen by 5-fold stratified CV on AUC (seed 411) |
- `company_group` forced into every model.
- Stability: the wrapper is repeated in each of the 5 CV folds; selection frequency per feature.
- Logistic assumptions needed for the wrapper (linearity of the log-odds for numbers: Box-Tidwell
  or empirical logit; no strong collinearity) are checked and shown here and again in step 7.

## Step 7. Final feature set
- A table: feature x method (filter, AIC, BIC, RFECV), with the reason for each final choice.
- **Selected set:** kept by the filter and by at least one wrapper, plus `company_group`.
- At most 5 categorical variables; any feature dropped by all methods is reported.
- Step 7 (models) compares: all features, the selected set, the PCA components, and Lasso /
  Ridge / Elastic Net (embedded).

## Step 8. Dimension reduction (guideline)
| Method | Settings tuned | Check |
|---|---|---|
| PCA | on the scaled training design; components by parallel analysis and explained variance | loadings, scree plot |
| t-SNE | perplexity 5, 15, 30, 50; 2 dimensions | trustworthiness, KL divergence; plots coloured by injury |
| UMAP | n_neighbors 5, 15, 50; min_dist 0.0, 0.1, 0.5 | trustworthiness; plots coloured by injury |
- Compared side by side: do injured crashes form a group?
- Plausibility as model features: PCA components can enter a logistic model (fitted on training,
  applied to test); t-SNE has no transform for new records and UMAP's is unstable, so they are
  for visualization only.

## Open for the student
1. Night flag or hour sine/cosine (or both into the selection)?
2. Vehicle age as a number or the "2023 or older" flag?
3. Keep RFECV, or only backward AIC / BIC?
