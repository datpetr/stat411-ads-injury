# Methods

*Data cleaning and the missing-value analysis are done. The other parts describe our plan.
They will be updated to show what we actually do.*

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

We then checked for repeated reports, labels written in different ways, values outside
possible ranges, and answers that contradict each other. We wrote every removed record
and the reason into a cleaning log.

## Missing Data Analysis

We counted missing values for each variable. To study why values are missing, we compared
the share of missing values between reporting companies. We used a permutation test with
a fixed seed: we shuffled the missing-or-not labels 10,000 times and counted how often the
shuffled data looked at least as different between companies as the real data. We report
Cramér's V as the effect size. We also used Little's test, which checks whether data are
missing completely at random. It assumes normally distributed data, so we use it only as
supporting evidence. To see what is linked to a missing injury status, we fitted a
logistic regression with the missing status as the outcome.

We did not fill in any missing value before the exploratory analysis.

## Exploratory Analysis

We summarized and plotted each numeric variable with histograms and box plots with jitter,
and measured links between numeric variables with Spearman rank correlations, which suit
skewed data. For each categorical predictor and injury, we used a chi-square test, Cramér's
V and odds ratios with 95% confidence intervals. When many cells had small expected counts,
we also computed a permutation p-value with a fixed seed. Records with a missing value of a
variable were left out of its comparison. We did not fill in any missing values for this
step.

## Imputation

After the exploratory analysis, we filled in the missing predictor values. We compared three
methods: the most common value, k-nearest neighbours (k = 5) and logistic regression. They
use the other predictors as inputs. They never use the injury outcome. Only 17 values are
missing, so they cannot show which method is best. We therefore hid 10% of the known values
of a variable, let each method guess them and counted the correct guesses. We repeated this
30 times with fixed seeds, without changing the saved data. We then compared the share of
each category before and after filling in, and repeated the chi-square test against injury
with and without the filled-in values. In modelling, the method is fitted again on the
training part of each cross-validation fold, so no information from the test part is used.

## Confirmatory Analysis

We tested the questions raised by the exploratory analysis. We wrote a test plan first,
checked the assumptions of each test and chose the test from the result. Our rule was: a
parametric test if its assumptions hold, otherwise resampling, and a rank test only if nothing
else works. For several groups we ran one overall (omnibus) test first and compared single
groups only after it, to keep the false-positive rate low. The chi-square test needs expected
counts of at least 5 in every cell (for larger tables, Cochran's rule); otherwise we used
Fisher's exact test or a resampled p-value. The t-test needs normal group means: this holds if
the data are normal or, by the central limit theorem, if each group has more than 25 x skew$^2$
records. We checked normality with the Shapiro-Wilk test and Q-Q plots, and equal variances
with the Levene test and the standard deviations. We checked the t-tests with a bootstrap and a
permutation test (10,000 resamples each). Every count test got an odds ratio and a measure
that fits the scale: phi or Cramér's V for nominal variables, gamma for ordered ones. To reduce
variance, we added a block variable to the comparison of means and tested whether the
difference was the same in every block. We checked for Simpson's paradox and other interactions
by comparing each odds ratio with the odds ratios inside subgroups (Mantel-Haenszel,
Breslow-Day, and the Gail-Simon test for a change of direction). We adjusted the p-values of the 12 main tests with the Holm method.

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
