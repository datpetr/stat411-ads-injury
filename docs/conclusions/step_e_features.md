# Step 6 conclusion: split, features, scaling, filter and wrapper

Status: split, features, scaling, filter and wrapper done (6 December 2026); dimension reduction (PCA, FAMD, LDA, t-SNE, UMAP) done (`src/step6i_dimension_reduction.py`, tables `6i_*`). Plan: [step_6_plan.md](../planning/step_6_plan.md). Notebook: `notebooks/08_step6_features_selection.ipynb`.
Code: `src/step6a_split_impute.py`, `step6b_features_eda.py`, `step6c_scaling.py`, `step6c2_age_scaling.py`, `step6c3_scaling_plan.py`, `step6d_selection.py`, `step6g_selection_figures.py`, `step6_tools.py`, `feature_tools.py`.
Tables: `reports/tables/6a_*` to `6g_*`. Figures: `reports/figures/step6_features/`. Data: `data/processed/step6_{train,test}_imputed.csv` (5 sets), `step6_features_{train,test}.csv`, `step6_design_{train,test}.csv`.
Replaces the 3 December version (data before the gaps and the new EDA).

## Objective
Build features from the EDA and step 5, scale them without leakage, and choose the features for the models with a filter followed by a wrapper.

## Definitions
- Leakage: information from the test set (or the outcome) used when fitting a step.
- z-score: (x - training mean) / training SD. Robust scaling: (x - median) / IQR.
- Filter: judge each feature alone (chi-square, ANOVA F, mutual information). Mutual information: how much knowing the feature reduces uncertainty about injury; here compared with the 95th percentile of values obtained with shuffled labels (chance).
- Wrapper: judge features inside a model: backward elimination by AIC or BIC, RFECV (recursive feature elimination with cross-validation).
- GVIF: generalized variance inflation factor (collinearity).

## What was done and found
| Step | Result |
|---|---|
| Split (6a) | stratified 80/20, seed 411: 1,372 training (142 injured), 344 test (36 injured). MICE refitted on training records only, without injury; test records filled with those models; 5 sets |
| Features (6b) | 15 candidates; near-copies (association 0.7+) removed: stopped and log speed (repeat movement group), old-vehicle flag (repeats vehicle age), hour sine and cosine (night flag kept: one column, checked in step 5); company and operator both kept (company is the confounder); 10 candidates, GVIF^(1/(2 df)) at most 1.15 |
| Scaling (6c) | one rule per column: dummies 0/1; vehicle age z (skew 2.3; robust scaling same shape; log gives -0.22 but the same AUC 0.70 and AIC 822.2 vs 823.0); log speed then z (skew 2.43 to 0.68; robust keeps it). Scaling does not change plain logistic regression; Lasso C = 0.05 gives AUC 0.50 unscaled, 0.67 with all columns z-scored, so penalized models z-score every column inside each fold |
| Filter (6d) | chi-square and ANOVA F (Holm): crash partner, partner contact 2+, road group; mutual information above chance adds ADS contact 2+, night, vehicle age; removed: operator (Holm 0.19), movement (0.72), weather (1.0); no near-zero variance column; company fixed |
| Wrapper (6d) | on the survivors + company: backward AIC keeps all 7, backward BIC keeps partner, company, partner contact 2+, RFECV keeps the 7 (11 columns, AUC 0.707); stability over 5 imputed sets: AIC and RFECV 80 to 100%, BIC 0 to 20% for road, ADS, night, age |
| Boruta (6h, secondary check) | package `boruta` 0.4.3; random forest depth 5, 100 rounds, alpha 0.05, all 10 candidates, 5 imputed sets: confirmed in all 5 sets: crash partner, road group, partner contact 2+, vehicle age; never confirmed: ADS contact 2+, night, company, operator, movement, weather. Kept although not confirmed: **company** (confounder of the operator effect, 1.33 crude to 1.93 within company; a forest cannot see this role), **ADS contact 2+** (rare flag, 6% of records; replicated in the archive, OR 2.7 and 2.3; AIC and RFECV; rank 3 in set 1), **night** (weakest: AIC and RFECV keep it, BIC and Boruta reject it, no replication; exploratory). Step 7 compares the full set with a set without ADS 2+ and night |
| Dimension reduction (6i) | refitted inside 15 CV folds on the 13 columns (238 distinct profiles). Parallel analysis keeps 6 PCA and 8 FAMD components (80% rule: 9). CV AUC: logistic on 13 columns 0.695, PCA 0.682, FAMD 0.680, first 2 components 0.61, LDA one axis 0.705 (SD 0.035). t-SNE (perplexity 30, trustworthiness 0.967) and UMAP (0.958) on a Gower distance keep neighbours better than PCA (0.908) but injured crashes form no region (silhouette about 0). Kernel PCA and MDS skipped (student) |
| Logistic checks | GVIF 1.19; Box-Tidwell p 0.54 (age linear); largest Cook's distance 0.086; 10.9 events per column in the selected set, 6.8 for all candidates |

## Conclusion
**Selected set (7 features, 13 columns):** crash partner (4), road group (3), company (2, fixed), ADS contact 2+, partner contact 2+, night, vehicle age (z-scored). Crash partner, company and partner contact 2+ are chosen by all three wrappers; road, ADS contact, night and vehicle age by two of three (BIC is stricter), so they are weaker.
**Dimension reduction:** no reduction beats the original columns; step 7 uses the 13 columns, plus LDA as one extra input. t-SNE and UMAP are pictures only.
**Dropped:** sv_movement, weather, operator_present (filter), speed_mph (its features repeat movement); earlier Within ODD and month. Operator stays a confounding check from step 5.

## Decisions taken as defaults (student: "okay good", 6 Dec; to confirm)
Mutual information as a filter rule kept; operator out of the model; final set = the 7 features (the BIC set of 3 is compared in step 7); night and vehicle age kept; dummies 0/1 with all columns z-scored inside the folds for penalties.

## Limitations
- 142 injuries in the training set; 10.9 events per column for the selected set.
- The filter tests are weaker on the training set (n = 1,372) than in step 5 (all 20 sets, n = 1,716); ADS 2+, night and vehicle age are borderline.
- Night is exploratory (it did not replicate in the archive file).
- Dropping movement removes the speed information.
- Selection on imputed set 1; stability checked on 5 sets only.

## Likely oral questions
1. Why filter first, then wrapper? The filter is cheap and removes features with no link; the wrapper judges the survivors together in a model.
2. Why use mutual information? It sees non-linear and non-monotone links, but a value must be above what shuffled labels give.
3. Why not scale everything the same way? Dummies would lose their meaning, speed is skewed, vehicle age is short-tailed; each column gets what fits it; penalties need all columns on one scale.
4. Why is robust scaling not used? It does not change the shape: skew stays 2.43 for speed, 2.31 for vehicle age.
5. Why is company kept although it has no link? It is a confounder of the operator effect.
6. Why does BIC choose fewer features? Its penalty is log(n) times larger than AIC's.
7. Is there leakage? The split comes first; imputation, scaling, filter and wrapper use the training set only.
