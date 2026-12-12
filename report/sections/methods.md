# Methods

## Data Preprocessing

Two datasets are available from the source page, where last one was considered. Before any assessment of the methods or modeling, observations underwent changes: verification of uniqueness of one crash and vehicle ID for every observation, standardization of the variables' labels and evaluation of impossible values against NHTSA's definitions [3]. 

Missings patterns were assessed before any step of imputation. Little's test was applied first in order to figure whether we have missing completely at random (MCAR), consequentially chi-square with Cramer's V or Welch's t-test were applied to assess whether there is a pattern behind missing values.

Missingness was addressed by multiple imputation (MICE) [7]. Distinct methods were used for filling empty fields: logistic models for categorical columns and predictive mean matching (PMM) for numerical one. Before any imputation analysis or runs 28 records with unknown injury outcome were excluded from the modeling. With Rubin's Rules [8] on disposal 10 runs were applied to generate 20 completed datasets. Since the MAR cannot be statistically distinguish from MNAR, a sensitivity analysis came to a hand. Delta adjustment was applied in other words filled in and unknown outcomes were shifted on purpose, to asses whether conclusions would changed so much if we had had other values.

## Exploratory and Confirmatory Analysis

In order to detect any trends or missing values, description and relation to a target (injury) had to be studied. Statistic such as Cramer's V, odds ratios and Goodman and Kruskal's gamma to study relation between target and predictors. Moreover, in order to evaluate relations among predictors were also taken into an account Spearman's rho, correlation ratio, generalized VIF were utilized.

Exploratory and confirmatory analysis revealed some hypotheses, encouraging create a plan for statistical test. First of all statistical tests such as Chi-Square, and Fisher's exact (for the case when some expected counts were less than 5). Thanks to CLT Welch's t test or Welch's were possible to applied with not normal data, where bootstrap confidence intervals and permutation t-test were applied as a plausibility check. Test such as Mantel-Haenszel was applied in order to make results more robust. Confounding, interactions and Simpson's paradox were taken into account across strata. Holm's methods allowed to adjust 14 p-values, opening a gate for tests to be replicated on the archive file (July 2021 to June 2025).

## Features and Dimensions Reduction

Data split (80/20 proportion) was applied on observations stratified by injury (seed 411). In order to avoid data leakage all methods, that involves training data, were applied on training part (including filled in methods). Features that have a moderate to high measure of association (0.7 or greater), one with stronger link to a target was kept. 

Dummy columns (0 or 1) were not touched, while numerical one was scaled by a z-score. 

Next features selection consisted of several parts: a filter and several wrappers. Chi-square, ANOVA F, mutual information against shuffled labels, then distinct wrappers with recursive elimination with AIC and BIC scores were applied on remained predictors (runs were done with usage of cross-validation). To be short in order to be chosen two wrappers have to agree. Further BORUTA [9] and company as confounder were applied for a plausibility check. 

After feature selection step PCA, FAMD and LDA were applied for dimension reduction. Every of aforementioned dimension reduction techniques were evaluated with a help of cross-validation by AUC of logistic model. For visualization check of results t-SNE and UMAP (with Gower distance) were plotted.


## Modeling and Evaluation

In order to reproduce injury from a data most appropriate model was binary logistic regression. During the modeling an issue of almost non-existences of injuries in the parking lots groups arose. In order to cope with that problem Firth's penalized likelihood was granted to be used. 

Consequentially linearity of the log-odds, collinearity and goodness of fit were checked. In order to reduce of the effect of overfitting Ridge, Lasso and Elastic Net came to a hand, where strength of every penalty was chosen by minimization of the log-loss score in cross-validation.

In order to understand more how variables might have hidden mutual effect interaction term between distinct pairs were introduced. Firth likelihood-ratio (with Holm correction) was used for evaluating the validity of interaction with a help of cross-validation score.

Imbalance was presented in the data, leading the following criteria usage: class weights, SMOTE-NC and Rose; on original data. Cross-validation (5 outer folds, each repeated 3 times, having 5 inner folds) corrected Youden's J. Models AUC, that was proceed by resampled t-test [6]. The main rule for final model choice is to have regularized models without focus on the balancing with the lowest possible cross-validated log-loss score. In the case of a tie Ridge model should be chosen. Next using AUC test set was proceed once across different metrics such as sensitivity, F1 and other metrics.

Everything else was done in Python with pandas, SciPy, statsmodels, scikit-learn, imbalanced-learn, umap-learn and Boruta; The Firth, MICE, FAMD, ROSE and DeLong steps were written by ourselves.