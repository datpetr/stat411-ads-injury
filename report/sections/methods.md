# Methods

*So far, only data cleaning has been done. The other parts describe our plan. They will be
updated to show what we actually do.*

## Data Cleaning

Each record describes one ADS vehicle in one crash. We cleaned the data in three steps:

1. We kept only the latest version of each report.
2. We kept reports that name ADS as the engaged system.
3. We kept one record for each combination of crash ID and vehicle ID.

We marked injury as "no" when the report said there was no injury, including cases with
only property damage. We marked it as "yes" for minor, moderate, serious and fatal
injuries. If the injury level was unknown, we treated the outcome as missing.

For the predictors, we treated blank, unknown and hidden (redacted) answers as missing.
There is one exception: an unknown crash partner was placed in the "Other/unknown" group.
We combined the crash partners into five groups.

## Exploratory Analysis and Missing Data

First, we will summarize and plot the data. Then we will study the pattern of missing
values and test it. Only after that will we fill in missing values (imputation). Finally,
we will compare each filled-in variable before and after.

To measure the link between each categorical predictor and injury, we will use chi-square
tests, odds ratios with 95% confidence intervals, and Cramér's V.

## Confirmatory Analysis

We will use statistical tests to check the questions raised by the exploratory analysis.
Before each test, we will check its assumptions. If they are not met, we will use a
non-parametric test.

## Features and Dimension Reduction

We will create new variables (features) and select the useful ones. We will also use
principal component analysis (PCA) to summarize the variables with fewer components. To
visualize the data, we will use t-SNE or UMAP and compare different settings.

## Modelling and Evaluation

We will split the data into a training set and a test set. We will also use
cross-validation on the training set and fix the random seed so that results can be
repeated. Steps that learn from the data, such as filling in values, scaling, selecting
variables and balancing the classes, will use only the training data. This keeps
information from the evaluation data out of model building.

We will fit logistic regression and check its assumptions. We will also fit Ridge, Lasso
and Elastic Net. We will compare models with and without methods that handle the unequal
numbers of injury and no-injury cases. To compare them, we will use sensitivity,
specificity, Cohen's kappa, ROC AUC and F1 score.
