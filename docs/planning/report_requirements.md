# Report checklist

Status: 2026-12-02. Source: [official guidelines](../course_guidelines.md).
**Due: 27 December 2026, 11:59 p.m.** (ODTUCLASS-Turnitin).

## Urgent: check with the instructor
- [x] **Dataset approval received** (confirmed by the student, 26 November 2026). Not
      recorded: the approved link, and whether using only the current file was discussed.
- [ ] **Missing data.** The rule: the dataset must contain missing values; if it does not,
      create 5-10%. Current table: 17 of 19,184 predictor cells (0.09%, weather left out),
      17 of 1,744 records (0.97%), plus 28 unknown outcomes (`src/03_missingness.py`).
      Is that enough, or must we create 5-10%? **Still unanswered.**

## Dataset rules
- [x] At least 200 observations and 10 variables (1,744 records; 12 candidate predictors)
- [ ] 2 to 5 categorical variables plus the response (5 candidates; fix the final list)
- [x] Not time series (month and hour are ordinary columns)

## Report content
- [ ] A. Introduction and data source: problem, aim, variables (drafted)
- [ ] B. Cleaning. Done: tidy data (`src/02_tidy_checks.py`, cleaning log); missingness
      mechanism (`src/03_missingness.py`, [conclusion](../conclusions/step_b_data_cleaning.md)).
      Imputation done after EDA (`src/05_imputation.py`,
      [conclusion](../conclusions/step_b_imputation.md)); before/after distributions very
      similar (max change 0.04 points). **Open:** the 5-10% rule (instructor)
- [x] C. EDA **before imputation**: descriptives, histograms, box plots with jitter;
      correlation matrix and scatter plots; chi-square, odds ratios, Cramer's V; mosaic plot
      (`src/04_eda.py`, [conclusion](../conclusions/step_c_eda.md)). Scatter plots are in the
      notebook only; no interactive plots
- [x] D. Confirmatory tests for EDA questions; show assumptions; report test and p-value
      (`src/07_assumptions.py`, `src/08_confirmatory.py`, `src/09_bootstrap_transform.py`,
      `src/10_simpson.py`, `src/11_robustness.py`, `src/12_replication.py`, `src/13_interactions.py`, [plan](step_d_test_plan.md),
      [conclusion](../conclusions/step_d_confirmatory.md)). Q-Q plots, blocking and Simpson's
      tables in the notebook; the report has a summary
- [ ] E. New features and EDA on them; feature selection; PCA; t-SNE or UMAP with tuning;
      compare; discuss as model inputs
- [ ] F. Seeded train/test split, CV, no leakage; binary logistic regression with
      assumption checks (linearity of log-odds); Ridge, Lasso, Elastic Net with tuning;
      SMOTE, ROSE or cost-sensitive; balanced against imbalanced
- [ ] G. Models with all features, selected features and reduced dimensions; compare with
      penalized and balanced models; sensitivity, specificity, Kappa, ROC/AUC, F1;
      interpret coefficients against the EDA; say which assumptions held
- [ ] Sensitivity analysis on manual-driving records (our addition, not required)

## Format
- [x] Article form: Abstract, Introduction, Methods, Results, Conclusion
      (`report/`, `uv run python src/report.py`)
- [ ] 5 to 8 pages (draft: 6 after the trim, last page references only; about 3 pages left for E to G)
- [ ] IEEE conference format. The draft imitates it: `IEEEtran.cls` is not installed
- [ ] Times New Roman 12 pt. The draft uses a Times-like font; Times New Roman is not
      installed
- [ ] Numbered captions: table headings above (done), figure descriptions below
- [x] AI tools and purposes stated (keep up to date)
- [ ] Similarity below 30%. **The student should rewrite the text in their own words** and
      be able to explain it
- [ ] Presentable on GitHub
- [ ] Confirm author line and whether a student ID is needed

## Open decisions
- [ ] Current file only (the AI prompt used both files)
- [ ] `within_odd` (1,727 Yes, 2 not Yes, 15 missing): drop?
- [ ] Weather: a yes/no weather variable could be the fifth categorical if `within_odd` is
      dropped
- [ ] Grouping of rare categories
