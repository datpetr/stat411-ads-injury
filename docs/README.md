# Where things are

The report is in `../report/` (`report/build/report.pdf`). The step notebooks are in
`../notebooks/`, in order: `01_data_preparation`, `02_eda_c1_univariate` to `05_eda_c4_missingness`, `06_step4_imputation`, `06b_filled_cells`, `07_step5_confirmatory`, `08_step6_features_selection`, `09_step7_models`, `10_step8_evaluation` (`.ipynb`).

| File | What is in it |
|---|---|
| [course_guidelines.md](course_guidelines.md) | **Official requirements.** The main reference |
| [work_log.md](work_log.md) | What was done and decided, by day. **Update after each step** |
| [planning/report_requirements.md](planning/report_requirements.md) | Checklist; start here to see what is open |
| [planning/numbers.md](planning/numbers.md) | The source of every number in the report |
| [conclusions/step_b_data_cleaning.md](conclusions/step_b_data_cleaning.md) | Step B: cleaning and missing values, with decisions and oral questions |
| [conclusions/step_c_eda.md](conclusions/step_c_eda.md) | Step C: exploratory analysis, with hypotheses for step D |
| [conclusions/step_b_imputation.md](conclusions/step_b_imputation.md) | Step B, part 3: imputation of the 17 missing predictors |
| [conclusions/step_b_numeric_imputation_test.md](conclusions/step_b_numeric_imputation_test.md) | Step B, part 4: optional test of PMM and other methods on numeric variables |
| [conclusions/step_d_confirmatory.md](conclusions/step_d_confirmatory.md) | Step D: assumption checks, confirmatory tests, blocking, Simpson's paradox |
| [planning/step_d_test_plan.md](planning/step_d_test_plan.md) | Step D: test plan written before the final run, with the student's rules |
| [planning/step_e_plan.md](planning/step_e_plan.md) | Step E: features, selection, nested CV, PCA, t-SNE/UMAP; approved and run |
| [planning/step_f_plan.md](planning/step_f_plan.md) | Step F: logistic regression, assumptions, Ridge/Lasso/Elastic Net, balancing; approved and run |
| [planning/step_g_plan.md](planning/step_g_plan.md) | Step G: test-set evaluation, interpretation, archive check, report trim; approved and run |
| [project_brief.md](project_brief.md) | The first prompt written for the AI |
| [reporting_rules_comparison.md](reporting_rules_comparison.md) | Reporting rules, old against current |
| [engagement_and_merging_review.md](engagement_and_merging_review.md) | Manual-driving records; how others merge the files |
| [column_harmonization.md](column_harmonization.md) | Current against archive columns (for later) |
| [cross_file_duplicates.md](cross_file_duplicates.md) | Duplicate check between files (for later) |
| `SGO*.pdf` | NHTSA data dictionaries and order texts |

## Routine after each analysis step
1. Run the script; keep its tables in `reports/` (script output).
2. Add an entry to the work log.
3. Update the section in `report/sections/` and `planning/numbers.md`; rebuild with
   `uv run python src/report.py`.
4. Tick the checklist.

Note the two folder names: `report/` is the report to submit; `reports/` holds tables and
figures written by the analysis scripts.
