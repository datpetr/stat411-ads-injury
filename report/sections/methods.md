# Methods

## Cleaning and Missing Data

The latest version of every observation was kept, reports with ADS involved, and one crash ID and vehicle ID is associated, and checked label variations, impossible values and associated fields against NHTSA's definitions [3]. Missingness was analyzed before any steps of imputation: counts and trends, a statical test of every missing value against each reported variable (chi-square with Cramér's V, or Welch's t-test), and Little's test of missing completely at random (MCAR).

Missing values were filled-in by multiple iterative variable-by-variable imputation (MICE) [7]: logistic models was utiliezed for categorical columns and predictive mean matching for numerical columns, 10 cycles, 20 completed data sets, filled by Rubin's rules [8]. The unknown outcomes are never filled in. Distributions were compared before and after imputation, and since missing at random (MAR) values cannot be distiguished from missing not at random (MNAR), sensitivity analysis was run, imputed values and unknown outcomes were shifted on purpose (delta adjustment) and recomputed with a logistic model.

## Exploratory and Confirmatory Analysis

Before imputation all variables were described and measured their relation with injury (target) (Cramér's V, odds ratios, gamma for ordered counts), additionaly the association between predictors was taken into account (Spearman's rho, correlation ratio, generalized VIF).

A test plan was written before any testing procedure. Counts were tested accross distinct tests such as chi-square, Fisher's exact test when expected counts were below 5. Welch's t-test or Welch's ANOVA with Games-Howell comparisons were used to asess numbers, with bootstrap intervals and permutation p-values as cross-checks. Confounding, interactions and Simpson's paradox were taken into account within a strata (Mantel-Haenszel, Breslow-Day, Gail-Simon). Tests included all 20 imputed sets and were aggregated, the 14 main p-values were adjusted by Holm's method, and the tests were replicated on the archive file.

## Features and Dimension Reduction

Records were splitted by 80/20 proportion, stratified by injury (seed 411). Everything that trained based on a data, involving a new imputation without the outcome (5 sets), was fitted on the training part only in order to avoid data leakcage. For two features with a measure of association 0.7 or greater, only the one with stronger link to injury was kept. Dummy columns were not changed (only 0/1) and numeric columns were scaled by a z-score method (speed after a log transformation); for every penalized model all columns were standrdized by a z-score with only usage of the training part of the cross-validation fold. Selection was consisted of two steps: a filter (chi-square, ANOVA F, mutual information against shuffled labels), consequentially three wrappers on the remained predictors (backward elimination with AIC and BIC, and recursive elimination with cross-validation). Features in order to be chosen have to have at least two agreed wrappers, additionaly company as a confounder and Boruta [9] were used as a plausability check. PCA, FAMD (PCA for mixed data) and LDA were rerun inside every training fold and evaluated by the AUC of a logistic model. t-SNE and UMAP on a Gower distance, were tuned by crediability, and utiliezed only as visualization of a simular observation.


## Modelling and Evaluation

Binary logistic regression was asessed, with Firth's penalized likelihood score with a level that has almost no injuries (separation), and linearity of the log-odds, collinearity, were asessed that might have impact on goodness of fit. Ridge, Lasso and Elastic Net were optimized on log-loss. For the imbalance was proceed on the raw data with class weights, SMOTE-NC and ROSE, adjustment on AUC and choice the label threshold by Youden's J. Models were assesed by nested cross-validation (5 outer folds repeated 3 times, 5 inner folds) and compared by the contrasted resampled t-test [6]. Before going to the test set rule has to be fixed for the decided model: the lowest cross-validated log-loss across the penalized models without balancing, ties to Ridge. The test set was assesed once (AUC with DeLong intervals, sensitivity, specificity, kappa, F1, Brier score; DeLong and McNemar tests with Holm's correction), and the archive file was asessed without rerunning.

Everything else was done in Python with pandas, SciPy, statsmodels, scikit-learn, imbalanced-learn, umap-learn and Boruta; The Firth, MICE, FAMD, ROSE and DeLong steps were written by ourselves.
