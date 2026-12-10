# Methods

## Cleaning and Missing Data

We kept the latest version of each report, reports with ADS engaged, and one record per crash
ID and vehicle ID, and checked label variants, impossible values and related fields against
NHTSA's definitions [3]. Missingness was studied before any imputation: counts and patterns,
a test of each missing flag against every observed variable (chi-square with Cramér's V, or
Welch's t-test), and Little's test of missing completely at random (MCAR).

We imputed by multiple imputation by chained equations (MICE) [7]: logistic models for
categories and predictive mean matching for numbers, 10 cycles, 20 completed data sets,
pooled by Rubin's rules [8]. The unknown outcomes are never filled in. We compared the
distributions before and after, and because missing at random (MAR) cannot be tested against
missing not at random (MNAR), we shifted the imputed values and unknown outcomes on purpose
(delta adjustment) and refitted a logistic model.

## Exploratory and Confirmatory Analysis

Before imputation we described each variable and measured its link with injury (Cramér's V,
odds ratios, gamma for ordered counts) and the links between predictors (Spearman's rho,
correlation ratio, generalized VIF).

We wrote a test plan before testing. Counts were tested by chi-square, or Fisher's exact
test when expected counts were below 5. Numbers were compared by Welch's t-test or Welch's
ANOVA with Games-Howell comparisons, with bootstrap intervals and permutation p-values as
cross-checks. Confounding, interactions and Simpson's paradox were checked within strata
(Mantel-Haenszel, Breslow-Day, Gail-Simon). Tests ran on all 20 imputed sets and were
pooled, the 14 main p-values were adjusted by Holm's method, and the tests were repeated on
the archive file.

## Features and Dimension Reduction

We split the records 80/20, stratified by injury (seed 411). Everything that learns from data,
including a new imputation without the outcome (5 sets), was fitted on the training part only.
Of two features with an association of 0.7 or more we kept the one more linked to injury.
Dummy columns stay 0/1 and numeric columns are z-scored (speed after a log); penalized models
z-score every column inside each fold. Selection had two stages: a filter (chi-square, ANOVA F,
mutual information against shuffled labels), then three wrappers on the survivors (backward
elimination by AIC and by BIC, and recursive elimination with cross-validation). We kept
features chosen by at least two wrappers, plus company as a confounder, and used Boruta [9] as
a secondary check. PCA, FAMD (PCA for mixed data; components by parallel analysis) and LDA
were refitted inside every training fold and judged by the AUC of a logistic model. t-SNE and
UMAP on a Gower distance, tuned by trustworthiness, serve only as pictures.

## Modelling and Evaluation

We fitted binary logistic regression, with Firth's penalized likelihood where a level has
almost no injuries (separation), and checked linearity of the log-odds, collinearity,
influence and goodness of fit. Ridge, Lasso and Elastic Net were tuned on log-loss. For the
imbalance we compared the plain data with class weights, SMOTE-NC and ROSE, tuning on AUC and
choosing the label threshold by Youden's J. Models were scored by nested cross-validation (5
outer folds repeated 3 times, 5 inner folds) and compared by the corrected resampled
t-test [6]. Before opening the test set we fixed the rule for the final model: the lowest
cross-validated log-loss among the penalized models without balancing, ties to Ridge. The test
set was scored once (AUC with DeLong intervals, sensitivity, specificity, kappa, F1, Brier
score; DeLong and McNemar tests with Holm's correction), and the archive file was scored
without refitting.

Everything was done in Python with pandas, SciPy, statsmodels, scikit-learn, imbalanced-learn,
umap-learn and Boruta; we wrote the Firth, MICE, FAMD, ROSE and DeLong steps ourselves.
