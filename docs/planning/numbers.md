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
| Injury rates: vulnerable road user 21 of 43, light vehicle 12%, fixed object 6%, heavy vehicle 3%; parking lot 1.4%, street 11.2% | Results, Fig. 2 | `reports/tables/04_injury_rate_by_level.csv` |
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

## Not from a script

| Statement | Source |
|---|---|
| Server date 16 November 2026 | HTTP `Last-Modified` header, checked 2026-11-26 |
| Current files cover 16 June 2025 to 15 October 2026 | NHTSA reporting page |
| Reporting rules, 30 s window, $1,000, five days | Third amended order; archive-period rules from the first and second amendments |
