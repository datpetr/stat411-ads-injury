# Report checklist

Status: 2026-12-03. Source: [official guidelines](../course_guidelines.md).
**Due: 27 December 2026, 11:59 p.m.** (ODTUCLASS-Turnitin).

## Urgent: check with the instructor
- [x] **Dataset approval received** (confirmed by the student, 26 November 2026). Not
      recorded: the approved link, and whether using only the current file was discussed.
- [ ] **Missing data.** The rule: the dataset must contain missing values; if it does not,
      create 5-10%. Current table: 17 of 19,184 predictor cells (0.09%, weather left out),
      17 of 1,744 records (0.97%), plus 28 unknown outcomes (`src/03_missingness.py`).
      Is that enough, or must we create 5-10%? **Still unanswered.** Note (2026-12-05):
      the guideline wording is a requirement, not an option (L21-22: "If it does not, you
      must randomly create missingness in 5-10% of the data"), and 0.09% is far below 5%.
      Without an instructor exemption, step B (and everything after it) would need a rerun
      with 5-10% created missingness.

## Dataset rules
- [x] At least 200 observations and 10 variables (1,744 records; 12 candidate predictors)
- [x] 2 to 5 categorical variables plus the response: crash partner, road type, movement,
      operator type, company (Within ODD dropped); listed in report Table I
- [x] Not time series (month and hour are ordinary columns)

## Report content
- [x] A. Introduction and data source: problem, aim, variables (updated after step G:
      company added to Table I, Within ODD marked as dropped, archive use stated)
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
- [x] E. New features and EDA on them; feature selection (filter, wrapper, embedded); nested
      CV; PCA, FAMD, LDA, kernel PCA; t-SNE and UMAP with tuning; compared; discussed as
      model inputs (`src/14_features.py`, `src/15_selection.py`, `src/16_dimension_reduction.py`,
      `src/17_more_reduction.py`,
      [plan](step_e_plan.md), [conclusion](../conclusions/step_e_features.md)). Train/test
      split (seed 411) already made here; step F must reuse the `split` column
- [x] F. Seeded train/test split, CV, no leakage; binary logistic regression with
      assumption checks (linearity of log-odds); Ridge, Lasso, Elastic Net with tuning;
      SMOTE, ROSE or cost-sensitive; balanced against imbalanced (`src/18_logistic.py`,
      `src/19_penalized.py`, `src/20_balancing.py`, [plan](step_f_plan.md),
      [conclusion](../conclusions/step_f_models.md))
- [x] G. Models with all features, selected features and reduced dimensions; compare with
      penalized and balanced models; sensitivity, specificity, Kappa, ROC/AUC, F1;
      interpret coefficients against the EDA; say which assumptions held
      (`src/21_evaluation.py`, [plan](step_g_plan.md),
      [conclusion](../conclusions/step_g_evaluation.md))
- [x] Sensitivity analysis on manual-driving records (our addition, not required):
      tests (`src/11_robustness.py`) and models (`src/22_not_engaged.py`); nothing changes

## Format
- [x] Article form: Abstract, Introduction, Methods, Results, Conclusion
      (`report/`, `uv run python src/report.py`)
- [x] 6 to 8 pages (the newly pasted guidelines say 6 to 8 in section 4): 8 pages with
      step G and the conclusion, after removing Fig. 2
- [ ] IEEE conference format. The draft imitates it: `IEEEtran.cls` is not installed
      (2026-12-03: kept as is for now; the student did not choose to switch)
- [ ] Times New Roman 12 pt. The draft uses newtx (Times-like, 12 pt); Times New Roman is
      not installed (2026-12-03: kept as is for now)
- [x] Numbered captions: table headings above, figure descriptions below (checked in the
      PDF: Tables I to VII, Figures 1 and 2)
- [x] AI tools and purposes stated (keep up to date)
- [ ] Similarity below 30%. **The student should rewrite the text in their own words** and
      be able to explain it
- [ ] Presentable on GitHub
- [ ] Confirm author line and whether a student ID is needed

## Open decisions
- [x] Current file only (decided by the student on 26 November 2026; the archive is used
      only for replication and the model check)
- [x] `within_odd`: dropped (step E plan, approved)
- [x] Weather: dropped (count is 1 in 1,555 records)
- [x] Grouping of rare categories: road 4 groups, movement 6 groups, company 3 groups
- [ ] Guideline line "Write placebo in 5 different places": not in our saved copy; the student
      checks the official PDF
