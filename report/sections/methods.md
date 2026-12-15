# Methods

## Data Preprocessing

Two datasets are available from the source page, where the last one was considered. Before any assessment of the methods or modeling, observations underwent changes: verification of the uniqueness of one crash and vehicle ID for every observation, standardization of the variables' labels and evaluation of impossible values against NHTSA's definitions [3]. 

Missing patterns were assessed before any step of imputation. Little's test was applied first in order to figure out whether we have missing completely at random (MCAR); consequently, chi-square with Cramer's V or Welch's t-test were applied to assess whether there is a pattern behind missing values.

Missingness was addressed by multiple imputation (MICE) [7]. Distinct methods were used for filling empty fields: logistic models for categorical columns and predictive mean matching (PMM) for numerical ones (with 5 donors). Before any imputation analysis or runs, 28 records with unknown injury outcome were imputed before any testing and modeling. With Rubin's Rules [8] at disposal, there were 20 imputed datasets, where every one of them has 10 sequential cycles. Since MAR cannot be statistically distinguished from MNAR, a sensitivity analysis came in handy. Delta adjustment was applied, in other words, filled in and partner contact areas and the unknown-injury odds were shifted on purpose, to assess whether conclusions would change so much if we had had other values. During imputation, the target variable was left out in order to avoid data leakage. Next, on the training part only, MICE was recomputed (5 sets), where modeling and selection used these datasets. The limitation of excluding the outcome from the imputation is weakening the relation between the filled-in values and the injury.

## Exploratory and Confirmatory Analysis

In order to detect any trends or missing values, the description and relation to a target (injury) had to be studied. Statistics such as Cramer's V, odds ratios and Goodman and Kruskal's gamma were used to study the relation between target and predictors. Moreover, in order to evaluate relations among predictors, Spearman's rho, correlation ratio and generalized VIF were also taken into account.

Exploratory and confirmatory analysis revealed some hypotheses, encouraging the creation of a plan for statistical tests. First of all, statistical tests such as Chi-Square and Fisher's exact (for the case when some expected counts were less than 5) were applied. Thanks to CLT, Welch's t test or Welch's were possible to apply with non-normal data, where bootstrap confidence intervals and permutation t-tests were applied as a plausibility check. Tests such as Mantel-Haenszel were applied in order to make results more robust. Confounding, interactions and Simpson's paradox were taken into account across strata. Holm's method allowed adjusting 14 p-values, opening a gate for tests to be replicated on the archive file (July 2021 to June 2025).

## Features and Dimensions Reduction

Data split (80/20 proportion) was applied on observations stratified by injury (seed 411). In order to avoid data leakage, all methods that involve training data were applied on the training part (including filled-in methods). To be more specific, MICE was recomputed on the training part only, where the outcome was excluded, for the amount of 5 sets. For features that have a moderate to high measure of association (0.7 or greater), the one with the stronger link to a target was kept.

Dummy columns (0 or 1) were not touched, while numerical ones were scaled by a z-score. 

Next, feature selection consisted of several parts: a filter and several wrappers. Chi-square, ANOVA F and mutual information against shuffled labels, then distinct wrappers with recursive elimination with AIC and BIC scores, were applied on the remaining predictors (runs were done with the usage of cross-validation). To be short, in order to be chosen, two wrappers have to agree. Further, BORUTA [9] and company as a confounder were applied as a secondary check. 

After the feature selection step, PCA, FAMD and LDA were applied for dimension reduction (we have dummies, so the normality check is not necessarily needed). Every one of the aforementioned dimension reduction techniques was evaluated with the help of cross-validation by AUC of a logistic model. For visualization check of results, t-SNE (across the parameter perplexity: 5, 15, 30, 50) and UMAP (with Gower distance, across n_neighbors: 5, 15, 50) were plotted. Later, settings were compared by their reliability (trustworthiness with k = 10). The major limitation of the aforementioned filters and wrappers with Boruta is that nested CV after that was scored only on the selected features, encouraging the CV AUC to be optimistic. Moreover, the exploratory and confirmatory analyses used all observations, implying that the choice of candidate features was not done blind to the test part. 

## Modeling and Evaluation

In order to reproduce injury from the data, the most appropriate model was binary logistic regression. During the modeling, an issue of almost non-existent injuries in the parking lots groups arose. In order to cope with that problem, Firth's penalized likelihood was granted to be used. 

Consequently, linearity of the log-odds, collinearity and goodness of fit were checked. In order to reduce the effect of overfitting, Ridge, Lasso and Elastic Net came in handy, where the strength of every penalty was chosen by minimization of the log-loss score in cross-validation.

In order to understand more how variables might have a hidden mutual effect, interaction terms between distinct pairs were introduced. Firth likelihood-ratio (with Holm correction) was used for evaluating the validity of interactions with the help of a cross-validation score.

Imbalance was present in the data, leading to the following criteria usage: class weights, SMOTE-NC and ROSE; on original data. Cross-validation (5 outer folds, each repeated 3 times, having 5 inner folds) corrected Youden's J. Models' AUC was processed by a resampled t-test [6]. The main rule for the final model choice is to have regularized models without focus on the balancing with the lowest possible cross-validated log-loss score. In the case of a tie, the Ridge model should be chosen. Next, using AUC, the test set was processed once across different metrics such as sensitivity, F1 and other metrics.

The main limitation of the procedure is that wrappers, filter and Boruta worked out on the whole dataset, where later nested CV scored only on the selected features.

Everything else was done in Python with pandas, SciPy, statsmodels, scikit-learn, imbalanced-learn, umap-learn and Boruta; the Firth, MICE, FAMD, ROSE and DeLong steps were written by ourselves.