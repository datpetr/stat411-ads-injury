# Methods

*Only the cleaning has been carried out. The other subsections are plans and will be
revised to describe what is actually done.*

## Data Cleaning

One record stands for one ADS vehicle in one crash. We kept the latest version of each
report, kept reports that name ADS as the engaged system, and kept one record per incident
identifier and vehicle identifier. The injury response is "no" for the labels reporting no
injury (including property damage only) and "yes" for minor, moderate, serious and fatal
injury. Unknown severity is a missing response. Blank, unknown and redacted values of the
predictors are treated as missing, except that an unknown crash partner is placed in an
"Other/unknown" level. Crash-partner labels are grouped into five levels.

## Exploratory Analysis and Missing Data

Descriptive statistics and plots come first, then the study of the missingness mechanism
and tests, and only then imputation, followed by a comparison of each imputed variable
before and after. Associations of categorical predictors with injury are measured by
chi-square tests, odds ratios with 95% confidence intervals and Cramér's V.

## Confirmatory Analysis

Questions raised in the exploratory analysis are tested after checking assumptions;
non-parametric tests are used where the assumptions fail.

## Features and Dimension Reduction

New features, feature selection, principal component analysis, and t-SNE or UMAP with
tuned hyperparameters.

## Modelling and Evaluation

A train/test split with a fixed seed and cross-validation. Imputation, scaling, encoding,
feature selection and resampling are fitted on training data only. Models are logistic
regression with assumption checks, Ridge, Lasso and Elastic Net, with and without
treatment of class imbalance. They are compared by sensitivity, specificity, Cohen's
kappa, ROC AUC and F1.
