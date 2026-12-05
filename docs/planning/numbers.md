# Where each number in the report comes from

Update this file whenever a number enters or changes in `report/`.

| Number in the report | Section | Source |
|---|---|---|
| Records at each cleaning step: 1,792; 1,745; 1,745; 1,744 | Results, Data Cleaning (text) | `src/01_build_clean.py`, `reports/tables/01_row_counts_current.csv` |
| Known injury status 1,716; injury 178 (10.4%); unknown 28 | Abstract, Results, Conclusion | same |
| Incident months April 2025 to October 2026 | Introduction | `src/01_build_clean.py` (printed) |
| Missing: within ODD 15, road type 1, movement 1; none for speed, model year, hour | Results, Missing Data (text) | `reports/tables/01_missing_counts_current.csv` |
| Within ODD: 1,727 Yes, 2 No, 15 missing | Results | `src/01_build_clean.py` (printed) |
| 51 records "Verified Not Engaged" | Conclusion | `src/comparison/02_compare_sources.py` (printed) |
| Five levels of the crash-partner variable | Methods | `src/01_build_clean.py` |
| 47 older versions and 1 duplicate removed | Results | `data/processed/cleaning_log_current.csv` |
| No repeated IDs, impossible values or label variants; 16 speed and movement contradictions (11 and 5; 1 to 27 mph) | Results | `src/02_tidy_checks.py`, `reports/tables/02_tidy_checks.csv` |
| Within ODD missing: all 15 company-confidential; Nuro 8 of 8; none for Waymo (1,441) | Results (figure in the notebook only since the trim) | `src/03_missingness.py`, `reports/tables/03_missing_within_odd_by_company.csv` |
| Permutation test within ODD: chi-square 1,556.4, p = 0.0001, V = 0.945 | Results | `reports/tables/03_missing_tests.csv` (seed 411, 10,000 permutations) |
| Little's test: chi-square 26.9, df 6, p = 0.00015 | Results | `reports/tables/03_missing_tests.csv`, `src/missing_data.py` |
| Unknown injury: Zoox 9 of 93, Waymo 18 of 1,441 (chi-square 72.6, p = 0.038, V = 0.20 in the notebook only) | Results | `reports/tables/03_missing_injury_by_company.csv`, `03_missing_tests.csv` |
| Odds ratios for unknown injury: Zoox 9.2 (3.7 to 22.9), vulnerable road user 5.1 (1.6 to 16.5), speed 1.4 per 10 mph (text since the trim) | Results | `reports/tables/03_missing_injury_logit.csv` |
| Injury share 11.8% if all 28 unknown were injuries, against 10.2% if none | Results | Arithmetic: 206/1,744 and 178/1,744 |
| Speed zero 51.5%; skew 2.43, -2.18, 6.01, 0.10, -0.32, -0.13; means by injury | Results, Table II | `src/04_eda.py`, `reports/tables/04_numeric_summary.csv` |
| Injury rates and counts per band of speed, hour, model year, contact areas; ADS 2+ 23% (21 of 90), partner 2+ 36% (20 of 56) | Results, Fig. 1 | `src/04_eda.py`, `reports/tables/04_rates_by_band.csv` |
| Within light-vehicle partners: ADS 2+ 37% (54 records) and partner 2+ 35% (48) against 11% | Results | `reports/tables/04_facts.csv` |
| Median speed of moving records 9 and 11 mph (832 records) | Notebook, conclusion | `reports/tables/04_facts.csv` |
| 92.6% of model years 2024 or later; 264 records without partner contact, 87% object or unknown partner, mean speed 13.6 against 5.0 mph | Results | `src/04_eda.py`, `reports/tables/04_facts.csv` |
| Spearman correlations: speed and partner contact -0.36; with injury at most 0.10 | Results | `reports/tables/04_spearman.csv` |
| Chi-square, df, p, Cramér's V for crash partner, road type, movement, operator type, company | Results, Table III | `reports/tables/04_chi_square.csv` (seed 411, 10,000 permutations) |
| Injury rates: vulnerable road user 21 of 43, light vehicle 12%, fixed object 6%, heavy vehicle 3%; parking lot 1.4%, street 11.2% | Results (text; the figure was removed in step G) | `reports/tables/04_injury_rate_by_level.csv` |
| Odds ratios: vulnerable road user 7.04 (3.77 to 13.12); parking lot 0.11 (0.03 to 0.45) | Results | `reports/tables/04_odds_ratios.csv` |
| Company 10.6% and 9.2%; V operator type and company 0.65 | Results | `04_chi_square.csv`, `04_injury_rate_by_level.csv`, `04_cramers_v_predictors.csv` |

| Share of hidden values recovered: road type 68, 69, 74%; movement 43, 65, 72% (most common, k-NN, logistic) | Results (figure in the notebook only since the trim) | `src/05_imputation.py`, `reports/tables/05_imputation_accuracy.csv` (seeds 411 to 440) |
| 17 values filled: street, proceeding straight, 15 x "Yes" | Results | `reports/tables/05_imputed_values.csv` |
| Largest change in a category share below 0.04 points | Results | `reports/tables/05_distribution_before_after.csv` |
| Chi-square with and without filled values: 15.13 and 15.12; 17.12 and 17.12 | Results | `reports/tables/05_sensitivity_complete_vs_filled.csv` |

| Assumption checks: Shapiro-Wilk, Levene, Breslow-Day (p < 0.001 partner contacts) | Results, Confirmatory | `src/07_assumptions.py`, `reports/tables/07_assumptions.csv` |
| Expected counts 4.5 (vulnerable road users), road type 7 levels (5 or fewer records in three), 4 groups met; large-sample rule (178 against 167 needed); SD 1.44 and 1.08 | Results, Confirmatory | `src/07_assumptions.py`, `reports/tables/07_assumptions.csv` |
| Confirmatory tests, Table IV and text: chi-square 100.8, 12.7, 12.5, 33.9, 26.2, 0.7; Fisher; OR 9.2, 0.16, 4.9, 4.5, 1.1; V 0.24, 0.09; phi; gamma 0.67, 0.65; Welch differences -0.26 (-0.48 to -0.04), +0.5 (-0.6 to 1.6), +2.0 (-0.8 to 4.8), p = 0.019; Holm p; 49% against 9%, 2.0% against 11.2% | Results, Table IV | `src/08_confirmatory.py`, `reports/tables/08_tests.csv` (resampling seed 411, 10,000 each) |
| Blocking: residual SD 1.12 to 1.02 and 12.6 to 10.6; differences -0.20 and +1.0 | Results, Confirmatory | `src/08_confirmatory.py`, `08_tests.csv` (columns `resid_sd`, `diff_blocked`) |
| Simpson's paradox: no reversal; parking OR 0.22 given crash partner; contact areas 8.4 and 6.3 given company | Results, Confirmatory | `src/10_simpson.py`, `reports/tables/10_simpson.csv`, `10_simpson_strata.csv` |
| No transform gives normality (log, Yeo-Johnson, Lambert W) | Results, Confirmatory | `src/09_bootstrap_transform.py`, `reports/tables/09_transformations.csv` |
| Archive replication: 1,466 records, 8 of 8 significant results replicated, OR 6.3 and 0.18, stopped 7.1% against moving 13.1% | Results, Confirmatory | `src/12_replication.py`, `reports/tables/12_replication.csv` |
| Sensitivity: no conclusion changes without the 16 contradictions or the 51 not engaged; model year significant if all 28 unknown are injuries | Results (Cleaning, Confirmatory), Conclusion | `src/11_robustness.py`, `reports/tables/11_sensitivity.csv` |
| Heavy vehicles fewer injuries than expected (adjusted residuals); trend test p < 0.001 | Results, Confirmatory | `reports/tables/11_adjusted_residuals.csv`, `11_trend.csv` |
| Detectable differences 0.3 years, 1.6 hours, 4 mph | Results, Confirmatory | `reports/tables/11_power.csv` |
| Interactions: no flip (Gail-Simon), no size difference (Breslow-Day) in 26 splits; model year x company p = 0.019; Zoox 8 of 28 and 3 of 56; without Zoox p = 0.51; residual SD 12.6 to 10.6 | Methods, Results, Confirmatory | `src/13_interactions.py`, `reports/tables/13_interactions.csv`, `13_block_interactions.csv`, `13_model_year_by_company.csv` |

| Training part 1,372 records, 142 injuries (seed 411, stratified 80/20) | Methods, Results (Features) | `src/14_features.py` (printed), `data/processed/sgo_ads_features.csv` |
| Night 14.7% against 8.2%, OR 1.91 (1.35 to 2.72), Holm p = 0.003; no change within companies | Results (Features) | `reports/tables/14_feature_tests.csv`, `14_rates.csv`, `14_simpson.csv` |
| Night in the archive: OR 0.93, p = 0.69 | Results (Features) | `reports/tables/14_night_archive.csv` |
| Five features removed, LR p 0.19 to 0.80; GVIF^(1/2df) at most 2.06; ten candidates | Results (Features) | `reports/tables/14_redundant_pairs.csv`, `14_vif.csv`, `14_candidates.csv` |
| Table V: filter, AIC, Lasso frequencies, outer-fold shares; company p = 0.61 | Results, Table V | `src/15_selection.py`, `reports/tables/15_selection.csv`, `15_stability.csv` |
| Nested CV AUC 0.744 (0.042), 0.716 (0.053), 0.730, 0.745; corrected p 0.11, 0.47, 0.78 | Results (Features) | `reports/tables/15_nested_cv.csv` (seeds 411 to 413 outer, 5 x 3 folds) |
| PC1 12%, PC2 10%; 8 components (60%) by parallel analysis; 13 by the 80% rule | Results (Features) | `src/16_dimension_reduction.py`, `reports/tables/16_pca_rules.csv`, `16_pca_variance.csv` |
| Trustworthiness 0.996 (t-SNE perplexity 30), 0.994 (UMAP 15, 0.1), 0.860 (PCA); silhouette at most 0.18; Procrustes 0.65 to 0.81 | Results (Features), Fig. 2 | `reports/tables/16_tuning.csv`, `16_stability.csv` |
| FAMD 0.727 (9 dimensions), kernel PCA 0.741 (20 components), LDA 0.730; corrected p 0.35, 0.71, 0.15; LDA axis inputs; Box's M p < 0.001 | Methods, Results (Features) | `src/17_more_reduction.py`, `reports/tables/17_nested_cv.csv`, `17_lda.csv`, `17_lda_assumptions.csv` |
| Linearity: contact areas linear against groups p = 0.002; shares 10.8%, 9.0%, 29.3%; vehicle age p = 0.97; hour spline p = 0.996 | Results (Models) | `src/18_logistic.py`, `reports/tables/18_linearity.csv`; shares from the training part (notebook F, Part 1) |
| Selected AUC 0.716 to 0.733 after banding | Results (Models) | `reports/tables/15_nested_cv.csv`, `20_summary.csv` |
| Backing/parking 0 of 31; Firth OR 0.14; GVIF at most 1.43; Hosmer-Lemeshow p = 0.46; one record DFBETAS > 1 | Results (Models) | `reports/tables/18_separation.csv`, `18_firth.csv`, `18_gvif.csv`, `18_fit.csv`, `18_influence_summary.csv` |
| Model ORs: vulnerable road user 6.0, parking 0.11, night 1.74, 3+ areas 6.6 | Results (Models) | `reports/tables/18_odds_ratios.csv` |
| Table VI and text: AUC, sensitivity, specificity, kappa, calibration slope and intercept, Brier, threshold 0.12; Holm p = 0.03 for the slopes | Results, Table VI | `src/20_balancing.py`, `reports/tables/20_summary.csv`, `20_comparisons.csv` (outer folds of step E, seeds 411 to 425 inner) |
| 815 distinct profiles in 1,372 records | Results (Features) | `reports/tables/16_facts.csv` |
| Table VII: test AUC, sensitivity, specificity, kappa, F1, calibration slope; test set 344 records, 36 injuries | Results, Table VII | `src/21_evaluation.py`, `reports/tables/21_test_metrics.csv` (settings fixed first in `21_final_settings.csv`) |
| Selected model AUC 0.687 (0.594 to 0.780), sensitivity 0.50 (0.34 to 0.66), 18 of 36; accuracy 0.66 to 0.75; intercept about 0, slope 0.53 to 0.67 | Results (Models) | `reports/tables/21_test_metrics.csv` |
| DeLong Holm p = 1.0 for all 23; McNemar Holm p < 0.001 for SMOTE-NC (all, PCA, penalized) and ROSE-PCA; specificity 0.36 to 0.38, sensitivity 0.75 to 0.78 | Results (Models) | `reports/tables/21_test_comparisons.csv`, `21_test_metrics.csv` |
| Test AUC below CV mean by 0.05 (selected) and 0.08 to 0.11; 19 of 24 within 2 SD | Results (Models) | `reports/tables/21_cv_vs_test.csv` |
| Firth all-features test AUC 0.660 | Results (Models) | `reports/tables/21_firth_test.csv` |
| Archive: 1,457 records, 139 injuries; AUC 0.68 to 0.70; intercept -0.45 to -0.78 | Results (Models) | `reports/tables/21_archive.csv` |
| Without the 51 not engaged: test AUCs change by at most 0.011 | Conclusion | `src/22_not_engaged.py`, `reports/tables/22_not_engaged_test.csv`, `22_not_engaged_or.csv` |
| Interpretation ORs (6.0, 6.6, 0.11, 0.25, 1.74, 0.29) and same signs for penalized models | Results, Conclusion, Abstract | `reports/tables/21_interpretation.csv` |

## Not from a script

| Statement | Source |
|---|---|
| 193 identical records; 8 pairs (16 rows) at the same month, time and city; one vehicle reported by operator and manufacturer | `src/02_tidy_checks.py`, `reports/tables/02_tidy_checks.csv` (16 after the version fix of 5 Dec 2026) |
| 47 older versions; updates changed the injury status of 7 crashes (5 no to yes, 1 yes to no, 1 no to unknown) | Query on the raw file, 5 Dec 2026 (walk-through 2.1): first against latest version of the 39 reports with more than one row; not yet in a script |
| Server date 16 November 2026 | HTTP `Last-Modified` header, checked 2026-11-26 |
| Current files cover 16 June 2025 to 15 October 2026 | NHTSA reporting page |
| Reporting rules, 30 s window, $1,000, five days | Third amended order; archive-period rules from the first and second amendments |
