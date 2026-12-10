# Methods

## Cleaning and Missing Data

The latest version of every observation was kept, reports with ADS engaged, and one record per crash ID and vehicle ID, and checked label variations, impossible values and associated fields against
NHTSA's definitions [3]. Missingness was analyzed before any imputation: amount and patterns, a statical test of every missing flag against each reported variable (chi-square with Cramér's V, or Welch's t-test), and Little's test of missing completely at random (MCAR).

Missing values were imputed by multiple iterative variable-by-variable imputation(MICE) [7]: logistic models was used for categorical columns and predictive mean matching for numerical columns, 10 cycles, 20 completed data sets, filled by Rubin's rules [8]. The undertemined outcomes are never filled in. Distributions were compared before and after imputiond, and since missing at random (MAR) cannot be verified against missing not at random (MNAR), sensitivity analysis was applied,imputed values and unknown outcomes were shifted on purpose (delta adjustment) and refitted a logistic model.

## Exploratory and Confirmatory Analysis

Before imputation each variable was described and measured its relation with injury (Cramér's V, odds ratios, gamma for ordered counts) and the association between predictors (Spearman's rho, correlation ratio, generalized VIF).

A test plan was written before testing. Counts were tested accross ditinct tests such as chi-square, or Fisher's exact test when expected counts were below 5. Numbers were assesed by Welch's t-test or Welch's ANOVA with Games-Howell comparisons, with bootstrap intervals and permutation p-values as cross-checks. Confounding, interactions and Simpson's paradox were taken into account within a strata (Mantel-Haenszel, Breslow-Day, Gail-Simon). Tests included all 20 imputed sets and were aggregated, the 14 main p-values were adjusted by Holm's method, and the tests were replicated on the archive file.

## Features and Dimension Reduction

Records was split by 80/20 proportion, stratified by injury (seed 411). Everything that learns from data, including a new imputation without the outcome (5 sets), was fitted on the training part only. When two features with an measure of association 0.7 or more, only the one with stronger link to injury was kept. Dummy columns were not transformed (only 0/1) and numeric columns were scaled by a z-score method (speed after a log transformation); for every penalized models all columns were standrdized by a z-score with only usage of the training part of the cross-validation fold. Selection was consisted of two steps: a filter (chi-square, ANOVA F, mutual information against shuffled labels), consequentially three wrappers on the remained predictors (backward elimination by AIC and by BIC, and recursive elimination with cross-validation). Chosen features were kept by principle of aggrement of at least two wrappers, additionaly company as a confounder, and used Boruta [9] as a plausability check. PCA, FAMD (PCA for mixed data; components by asyncronical analysis) and LDA were rerunned inside every training fold and evaluated by the AUC of a logistic model. t-SNE and UMAP on a Gower distance, were tuned by crediability, and utiliezed only as visualization of a simular observation.


## Modelling and Evaluation

Binary logistic regression was rerun, with Firth's penalized likelihood with a level that has almost no injuries (separation), and linearity of the log-odds, collinearity, were assesed that might have impact on goodness of fit. Ridge, Lasso and Elastic Net were tuned on log-loss. For the imbalance was proceed on the raw data with class weights, SMOTE-NC and ROSE, tuning on AUC and choosing the label threshold by Youden's J. Models were assesed by nested cross-validation (5 outer folds repeated 3 times, 5 inner folds) and compared by the contrasted resampled t-test [6]. Before going to the test set rule has to be fixed for the decided model: the lowest cross-validated log-loss across the penalized models without balancing, ties to Ridge. The test set was assesed once (AUC with DeLong intervals, sensitivity, specificity, kappa, F1, Brier score; DeLong and McNemar tests with Holm's correction), and the archive file was asessed without rerunning.

Everything else was done in Python with pandas, SciPy, statsmodels, scikit-learn, imbalanced-learn, umap-learn and Boruta; The Firth, MICE, FAMD, ROSE and DeLong steps were written by ourselves.
