# Methods

## Data Cleaning

Each record describes one ADS vehicle in one crash. We kept the latest version of each
report, reports that name ADS as the engaged system, and one record per crash ID and vehicle
ID, and wrote every removed record into a cleaning log. Injury is "no" for no injury or
property damage only, and "yes" for minor to fatal injuries; an unknown level is missing.
Blank, unknown and hidden (redacted) predictor answers are missing, except that an unknown
crash partner forms its own group; a contact-area count is missing when only "Unknown" is
ticked, and 0 when the partner has no vehicle body (objects, pedestrians). Weather becomes
one variable, the most severe of the ticked conditions. All labels are in lower case, and
categories stay as text until the models. We found duplicates by NHTSA's crash and vehicle
IDs, and checked label variants, impossible values and each field against related ones,
using NHTSA's definitions [3].

## Missing Data Analysis

The cleaned data had only 0.6% missing predictor values, so, as the course asks, we removed
known values of the 11 predictors completely at random (MCAR) until each predictor had 7%
missing: within a column every known value had the same chance, whatever its value or
record (seed 411). We kept the true
values to score the imputation, and checked that the created gaps are not linked to injury,
the company or the hidden value. We compared the share of missing values between companies with a permutation test (10,000
shuffles, fixed seed) and Cramér's V, and used Little's test of missing completely at
random as supporting evidence, because it assumes normal data. A logistic regression showed
what is linked to a missing injury status.

## Exploratory Analysis

Before filling in any value, we described each numeric variable (histograms, box plots
with jitter, Spearman correlations, which suit skewed data) and compared injury rates
across bands. For categorical predictors we used chi-square tests, Cramér's V and odds
ratios with 95% intervals, with a permutation p-value where expected counts were small.

## Imputation

We compared the most common value, k-nearest neighbours (k = 5) and logistic regression,
using the other predictors but never the outcome. With only 17 missing values, we hid 10%
of the known values 30 times and counted the correct guesses. We compared the category
shares and the chi-square tests before and after filling in. In modelling, the method is
refitted inside each cross-validation fold.

## Confirmatory Analysis

We wrote a test plan before testing and chose each test from its assumption checks. Our
rule: a parametric test if its assumptions hold, otherwise resampling, and a rank test only
if nothing else works. For several groups we ran an overall (omnibus) test before comparing
single groups. Chi-square tests need expected counts of at least 5 (Cochran's rule for
larger tables), otherwise Fisher's exact test or a resampled p-value. A t-test needs normal
group means: true for normal data or, by the central limit theorem, when each group has
more than 25 x skew$^2$ records; we checked normality (Shapiro-Wilk, Q-Q plots) and equal
variances (Levene). Each count test has an odds ratio and phi, Cramér's V or, for ordered
variables, gamma. We used blocking to reduce variance, compared odds ratios inside
subgroups to find interactions and Simpson's paradox (Breslow-Day, Gail-Simon), repeated
the tests on the archive file, and adjusted the 12 main p-values with the Holm method.

## Features and Dimension Reduction

We first split the records 80/20 with stratification by injury (seed 411); every step that
learns from data used the training part only. New features came from the earlier findings:
grouped road type and movement, 0/1/2+ contact-area bands and their total, a night flag (8 p.m.
to 6 a.m.) and the hour as sine and cosine, vehicle age, a stopped flag and log speed, and
company (Waymo, Zoox, other). For pairs of features with an association above 0.7 we kept a
feature only if a likelihood-ratio test showed it added information given the other, and
checked the rest with generalized VIF. We then selected features with three methods: a
filter (Holm-adjusted tests and Cramér's V), a wrapper (backward elimination by AIC) and an
embedded method (Lasso with the one-standard-error penalty, kept if non-zero in 70% of 500
bootstrap samples). We kept features chosen by two methods, and company as a confounder.
To measure this honestly we used nested cross-validation: 5 outer folds repeated 3 times only
score, and the whole selection, the Lasso penalty and the number of principal components are
redone inside each outer training part. Models were compared by AUC with the corrected
resampled t-test [7]. For PCA we chose the number of components by parallel analysis, and we
compared it with FAMD (PCA for mixed data), LDA (one supervised axis) and kernel PCA (RBF,
tuned in the inner loop) on the same folds. We
tuned t-SNE (perplexity) and UMAP (neighbours, minimum distance) by trustworthiness, the
share of near neighbours that a map keeps.

## Modelling and Evaluation

We fitted binary logistic regression on the training part. We checked linearity of the
log-odds (Box-Tidwell, the linear term against one dummy per value, a spline for the hour),
separation (with Firth's correction where needed), collinearity, influence (DFBETAS) and fit
(Hosmer-Lemeshow, Stukel). Ridge, Lasso and Elastic Net were tuned on log-loss. For the
imbalance (10% injuries) we compared SMOTE-NC, ROSE and class weights with the imbalanced
fit. All 24 combinations of six models and four versions ran in the same nested
cross-validation; penalties, sampling ratio and the classification threshold (Youden's J)
were chosen in the inner folds, and resampling touched only training folds. Finally we
refitted every version on the whole training part, fixed its settings, and scored the test
part once: AUC with DeLong intervals and paired tests, sensitivity and specificity with
Wilson intervals, kappa and F1 with bootstrap intervals (2,000 samples), McNemar's test for
balanced against imbalanced labels, and Holm adjustment. As an extra check we scored the
archive file with the same settings.
