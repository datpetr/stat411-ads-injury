# Where each number in the report comes from

Update this file whenever a number enters or changes in `report/`.

| Number in the report | Section | Source |
|---|---|---|
| Records at each cleaning step: 1,792; 1,745; 1,745; 1,744 | Results, cleaning table | `src/01_build_clean.py`, `reports/tables/01_row_counts_current.csv` |
| Known injury status 1,716; injury 178 (10.4%); unknown 28 | Abstract, Results, Conclusion | same |
| Incident months April 2025 to October 2026 | Introduction | `src/01_build_clean.py` (printed) |
| Missing: within ODD 15, road type 1, movement 1; none for speed, model year, hour | Results, missing table | `reports/tables/01_missing_counts_current.csv` |
| Within ODD: 1,727 Yes, 2 No, 15 missing | Results | `src/01_build_clean.py` (printed) |
| 51 records "Verified Not Engaged" | Conclusion | `src/comparison/02_compare_sources.py` (printed) |
| Five levels of the crash-partner variable | Methods | `src/01_build_clean.py` |
| 47 older versions and 1 duplicate removed | Results | `data/processed/cleaning_log_current.csv` |
| No repeated IDs, impossible values or label variants; 16 speed and movement contradictions (11 and 5; 1 to 27 mph) | Results | `src/02_tidy_checks.py`, `reports/tables/02_tidy_checks.csv` |
| Within ODD missing: all 15 company-confidential; Nuro 8 of 8; none for Waymo (1,441) | Results, Fig. 1a | `src/03_missingness.py`, `reports/tables/03_missing_within_odd_by_company.csv` |
| Permutation test within ODD: chi-square 1,556.4, p = 0.0001, V = 0.945 | Results | `reports/tables/03_missing_tests.csv` (seed 411, 10,000 permutations) |
| Little's test: chi-square 26.9, df 6, p = 0.00015 | Results | `reports/tables/03_missing_tests.csv`, `src/missing_data.py` |
| Unknown injury: Zoox 9 of 93 (9.7%), Waymo 18 of 1,441 (1.2%); chi-square 72.6, p = 0.038, V = 0.20 | Results, Fig. 1b | `reports/tables/03_missing_injury_by_company.csv`, `03_missing_tests.csv` |
| Odds ratios for unknown injury (Table IV) | Results | `reports/tables/03_missing_injury_logit.csv` |
| Injury share 11.8% if all 28 unknown were injuries, against 10.2% if none | Results | Arithmetic: 206/1,744 and 178/1,744 |

## Not from a script

| Statement | Source |
|---|---|
| Server date 16 November 2026 | HTTP `Last-Modified` header, checked 2026-11-26 |
| Current files cover 16 June 2025 to 15 October 2026 | NHTSA reporting page |
| Reporting rules, 30 s window, $1,000, five days | Third amended order; archive-period rules from the first and second amendments |
