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

## Not from a script

| Statement | Source |
|---|---|
| Server date 16 November 2026 | HTTP `Last-Modified` header, checked 2026-11-26 |
| Current files cover 16 June 2025 to 15 October 2026 | NHTSA reporting page |
| Reporting rules, 30 s window, $1,000, five days | Third amended order; archive-period rules from the first and second amendments |
