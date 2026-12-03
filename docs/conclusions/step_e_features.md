# Step E conclusion: feature engineering, selection and dimension reduction

Status: done (3 December 2026). Plan: `docs/planning/step_e_plan.md` (approved by the student; nested CV added at the student's request). Notebook: `notebooks/step_e_features.ipynb`. Code: `src/14_features.py` (split, features, EDA, redundancy, Simpson, archive check of night), `src/15_selection.py` (filter, wrapper, embedded, nested CV), `src/16_dimension_reduction.py` (PCA, t-SNE, UMAP), `src/17_more_reduction.py` (FAMD, LDA, kernel PCA; step 4c, added by the student), `src/feature_tools.py` (feature lists, design matrix, likelihood-ratio test, GVIF, parallel analysis). Tables: `reports/tables/14_*.csv`, `15_*.csv`, `16_*.csv`, `17_*.csv`. Figures: `reports/figures/14_feature_rates.*`, `14_boxplots.*`, `16_pca_scree.*`, `16_tsne_grid.*`, `16_umap_grid.*`, `16_comparison.*`, `17_methods.*`. Data: `data/processed/sgo_ads_features.csv` (imputed current file, 1,716 records with known injury status, with a `split` column).

## Objective
Build features from the findings of steps C and D, explore them, select a set for the models, and see whether PCA, t-SNE or UMAP give useful inputs (guideline section E).

## Decisions taken before the run
1. `within_odd` dropped (1,742 Yes, 2 No).
2. Weather dropped (the weather count is 1 in 1,555 of 1,744 records).
3. Company kept as Waymo, Zoox, other: a confounder in step D.
4. The 28 unknown injury statuses left out of modelling.
5. Categorical variables from the dataset: crash partner, road type, movement, operator type, company (5, the course maximum). The binary flags in step E (night, operator present) are derived from these or from numeric columns.
6. Split first, then everything that learns from data on the training set only.

## Definitions
- Stratified split: the injury share is kept the same in the training and test parts.
- Data leakage: information from the test data reaching the model through any step (scaling, selection, PCA). Avoided by fitting every step on training data only.
- Correlation ratio (eta): how much of a numeric variable's variance the groups of a nominal variable explain, square-rooted; 0 to 1.
- Likelihood-ratio (LR) test: compares a logistic model with and without a feature; a small p means the feature adds information.
- Generalized VIF (GVIF): the VIF for a feature with several dummies; GVIF^(1/(2 df)) is compared with sqrt(5).
- Filter method: ranks each feature by its own link with the outcome, without a model.
- Wrapper method: searches feature sets by fitting the model (here backward elimination by AIC).
- Embedded method: the selection happens while the model is fitted (here the L1 penalty of Lasso sets some coefficients to zero).
- One-standard-error rule: the strongest penalty whose CV score is within one SE of the best; a simpler model that is about as good.
- Nested cross-validation: an outer CV loop that only scores, and an inner loop inside each outer training part that does all the choosing (features, penalty, number of components).
- Nadeau-Bengio corrected t-test: a paired t-test for repeated CV that inflates the variance because the training folds overlap.
- AUC: the chance that a random injury record gets a higher score than a random non-injury record; 0.5 is guessing.
- Average precision: the area under the precision-recall curve; with a rare outcome it is more informative than accuracy. A random score gets the base rate (0.10).
- Parallel analysis: keeps the components whose eigenvalue beats the 95th percentile of eigenvalues from the same data with each column shuffled.
- Trustworthiness: share of each point's near neighbours in the map that are also near in the original data (1 = perfect).
- Silhouette: how well points sit in their own group rather than the nearest other group (-1 to 1).
- Procrustes disparity: how different two maps are after the best shift, rotation and scaling (0 = same).

## Split
Stratified 80/20, seed 411: 1,372 training records (142 injuries), 344 test records (36). The test set is not used until step G.

## New features
`stopped`, `log_speed`, `road_group` (4), `movement_group` (6), `ads_areas_band` and `cp_areas_band` (0, 1, 2+), `total_areas`, `no_partner_contact`, `night` (hour 20 to 5), `hour_sin`, `hour_cos`, `vehicle_age`, `operator_present`, `company_group`. The plan had operator present as none / in vehicle / remote; remote alone has 7 records, so it became one flag. After grouping no level had fewer than 10 training records.

## EDA on the new features (training set, Holm over 15 tests)
- Crash partner V 0.28, road group V 0.10 (Holm p = 0.032), partner contact band gamma 0.21 (Holm p < 0.001), night OR 1.91 (1.35 to 2.72; 14.7% against 8.2%; Holm p = 0.003), hour cosine Holm p = 0.032.
- Not significant after Holm: movement group, company, stopped (OR 1.08), operator present, ADS contact band, log speed, vehicle age (+0.27 years, Holm 0.28), total contact areas (+0.20, Holm 0.11), hour sine.
- Welch tests: Levene and the large-sample rule checked first; total contact areas have unequal variances (Levene p < 0.001), which is why Welch is used.
- **Night is new:** step D tested mean hour, which cannot show an effect at both ends of the day. But night was found by exploring, and **it does not replicate in the archive file** (OR 0.93, 0.63 to 1.35, p = 0.69). It stays a candidate, with this warning.
- Simpson's check by company: no reversal; night MH OR 1.90, partner 2+ contact areas MH OR 6.35 (crude 4.53), Breslow-Day p = 0.13 and 0.57.

## Redundancy
Nine pairs above 0.7. LR tests decide which to keep: `stopped` and `log_speed` add nothing given movement group (p = 0.80, 0.24); `no_partner_contact` nothing given crash partner (p = 0.19); `cp_areas_band` nothing given `total_areas` (p = 0.59); `hour_cos` nothing given night (p = 0.78). Crash partner and the partner contact band (V = 0.81) both add information, so the partner contact information stays (in `total_areas`). Remaining GVIF^(1/(2 df)) at most 2.06. A first version dropped the weaker feature of each pair by p-value alone, which lost the partner contact areas; the LR rule replaced it. Ten candidates remain.

## Selection
| Feature | Filter | AIC | Lasso (1-SE) | Selected |
|---|---|---|---|---|
| Crash partner | yes | yes | 100% | yes |
| Road group | yes | yes | 100% | yes |
| Night | yes | yes | 99% | yes |
| Total contact areas | yes | yes | 97% | yes |
| Company group | no (p = 0.61) | yes | 98% | yes (2 votes; also fixed) |
| Operator present | no | yes | 62% | no |
| Movement group | no | no | 100% | no |
| Vehicle age | no | no | 72% | no |
| ADS contact band | no | no | 55% | no |
| Hour (sine) | no | no | 48% | no |

At the best-AUC penalty (C = 0.34) Lasso kept every feature in at least 82% of bootstrap samples, so it did not select; the 1-SE penalty (C = 0.094) is used for selection, the best-AUC penalty for the Lasso model. Company has no link on its own but enters with the others, as a confounder does.

## Nested cross-validation (5 folds x 3 repeats outer, 5 folds inner)
| Model | AUC (SD) | Avg. precision | vs all features |
|---|---|---|---|
| All 10 features | 0.744 (0.042) | 0.315 | - |
| Selected 5 | 0.716 (0.053) | 0.280 | -0.029, p = 0.11 |
| PCA, 8 components | 0.730 (0.043) | 0.283 | -0.015, p = 0.47 |
| Lasso | 0.745 (0.043) | 0.317 | +0.001, p = 0.78 |

No difference is significant (corrected t-test). Selection gives a smaller model, not a better one. Stability over 15 outer folds: crash partner, company, night 100%; road group 87%; total contact areas 80%; movement group and operator present 40%; ADS band 13%; vehicle age 7%; hour sine 0%.

## PCA
Standardized 20-column design. PC1 11.8%, PC2 9.6%; components kept: 80% rule 13, Kaiser 9, parallel analysis 8 (used; 60% of the variance). PC1: total contact areas, ADS band, Zoox against fixed objects and parking. PC2: operator present and the "other" company group. The variance is spread thinly because the inputs are mostly dummies; FAMD would be the proper method for mixed data.

## t-SNE and UMAP
Only 815 of 1,372 training records have a distinct combination of feature values, so the maps show tight groups of identical crashes; UMAP's spectral start failed for that reason and a PCA start was used. Trustworthiness: PCA (2 components) 0.860; t-SNE best perplexity 30 (0.996); UMAP best n_neighbors 15, min_dist 0.1 (0.994). Silhouette by injury at most 0.18: injuries do not form their own region. The vulnerable-road-user cluster holds many injuries. Other seeds keep trustworthiness (0.989 to 0.997) but move the clusters (Procrustes 0.65 to 0.81).

## FAMD, LDA and kernel PCA (plan step 4c, added by the student)
`src/17_more_reduction.py`; the same 15 outer folds as above (checked: the all-features scores are identical).

| Method | AUC (SD) | Inputs | vs all features |
|---|---|---|---|
| FAMD | 0.727 (0.041) | 9 | p = 0.35 |
| LDA | 0.730 (0.044) | 1 | p = 0.15 |
| Kernel PCA (RBF) | 0.741 (0.041) | 20 | p = 0.71 |

- **FAMD:** 9 dimensions by parallel analysis (64% of the variance). Dimension 1 is mostly total contact areas, fixed objects and parking, much like PC1. It is the proper method for mixed data, but here it gives the same result as PCA.
- **LDA:** one axis; the injury mean on it is 1.06, against -0.12. The inputs most correlated with it are vulnerable road user (r = 0.70), total contact areas (0.30), parking (-0.29), night (0.29) and heavy vehicle (-0.29). The assumptions fail: unequal covariances (Box's M chi-square 11,369, df 210, p < 0.001) and a non-normal axis (Shapiro p < 0.001). So LDA is read as a projection, not as a model with valid probabilities.
- **Kernel PCA:** gamma and components tuned by inner CV. The first grid had its best at the edge, so it was widened. Chosen: gamma 0.01 in 9 of 15 folds, 20 components in 12. It comes closest to all features, but its components have no meaning. A non-linear method gaining nothing suggests the link is close to linear on the log-odds scale; step F checks this directly.
- **Bug fixed during the run:** when a small inner fold lacked a rare level, the design matrix lost a column. The design now keeps the columns of its training data.

## Decisions for modelling (step F)
- Three input sets: **selected** (crash partner, road group, company group, night, total contact areas), **all** 10 candidates, and **8 principal components**, each fitted inside the training folds.
- t-SNE and UMAP are not model inputs: t-SNE cannot place new records, and both depend on the seed and have axes without meaning.
- FAMD, LDA and kernel PCA bring no gain over PCA or the features, so they are not added to step F (kept as checks).
- Expect an AUC of about 0.72 to 0.75 before balancing (the nested CV estimate).
- Read the night coefficient with the archive warning; read contact areas as partly a result of crash severity.
- Check the linearity of the log-odds for total contact areas (the only numeric selected feature) in step F.

## Limitations
- The rare-level rule and the reference levels use training counts only; no outcome information is used, but the levels were fixed once for the whole training set, not per fold.
- Night was found by exploring and does not replicate in the archive.
- PCA on dummies is approximate.
- Selection was done on imbalanced data; balancing comes in step F.
- Associations among reported crashes, not causes.

## Likely oral questions
1. Why split before creating features? Any step that learns from data (grouping, selection, scaling, PCA) would otherwise see the test records: data leakage.
2. Why nested CV? If the same folds choose the features and measure the score, the score is too optimistic. The inner loop chooses, the outer loop only scores.
3. Why does the selected model not beat the full model? Ten features with 142 injuries are not too many; selection buys simplicity, not accuracy. The difference (-0.03 AUC) is not significant.
4. Why the corrected t-test? CV folds share most of their training data, so the scores are correlated; the plain t-test would be too liberal.
5. Why was company kept although its filter p is 0.61? It enters with the other features (AIC and Lasso) and was a confounder in step D.
6. Why the 1-SE rule? At the best-AUC penalty Lasso kept every feature; the 1-SE rule picks a simpler model that scores about as well.
7. Why drop `stopped` when half the records are stopped? Movement group already contains stopped/parked; the LR test shows `stopped` adds nothing (p = 0.80).
8. Why did step D find nothing for hour but step E finds night? Step D compared mean hour; hour is circular, so injuries at 23:00 and 01:00 average to midday. But night does not replicate in the archive.
9. Why parallel analysis and not the 80% rule? With mostly dummy inputs the variance is spread thinly; the 80% rule needs 13 of 20 components. Parallel analysis keeps only components above noise.
10. Why not use UMAP or t-SNE coordinates as features? t-SNE cannot map new records; both change with the seed and their axes have no meaning.
11. What does trustworthiness 0.996 mean? Nearly every near neighbour in the map is also a near neighbour in the data.
12. Why do injuries not form a cluster? The features separate injuries only partly (AUC about 0.74), and many identical crash profiles contain both outcomes.
13. Why FAMD and not only PCA? Plain PCA on dummies gives rare levels a large weight after standardizing. FAMD weights each level by its share, so each nominal feature counts about as much as a numeric one. The result here was the same.
14. Why does LDA give only one dimension? LDA gives at most (number of classes - 1) dimensions; injury has 2 classes.
15. The LDA assumptions fail; why show it? As a projection it still shows the direction that separates the classes. Its AUC (0.730 with one number) shows how simple the signal is. Logistic regression does not need normal inputs or equal covariances.
16. Why tune kernel PCA inside the folds? The kernel width and the number of components are chosen with the outcome (by AUC), so choosing them on all the training data would leak into the score.
