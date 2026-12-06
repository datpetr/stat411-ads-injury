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

Before any imputation we counted the missing values per variable and per record, looked
at their pattern and at whether gaps occur together (phi between missing flags), and tested
the missing flag of each predictor against every observed variable and injury:
chi-square (a permutation p-value with 2,000 shuffles when expected counts are small) with
Cramér's V for categories, Welch's t-test for numbers. With many tests, we compare the
number of p-values below 0.05 with the number expected by chance. Little's test of missing
completely at random (MCAR) was run on the whole data set (categories as 0/1 columns, rare
levels joined) and then on subsets to find which variable causes a rejection; it serves as
supporting evidence, because it assumes normal data and cannot tell MAR from MNAR. A
logistic regression showed what is linked to a missing injury status.

## Exploratory Analysis

Before filling in any value, we described each variable (counts, means, quartiles,
skewness, histograms and box plots) and measured its link with injury: the injury share per
level with a Wilson interval, chi-square tests with Cramér's V and odds ratios with 95%
intervals (a permutation p-value where expected counts were small, Fisher's exact test for
2 x 2 tables), gamma for ordered counts, and a logistic fit for numbers. Links between
predictors used Cramér's V (two categories), the correlation ratio eta (category and
number) and Spearman's rho (two numbers), and the generalized VIF for collinearity. To look
for Simpson's paradox and confounding, we computed odds ratios inside strata (company, year,
partner), the Mantel-Haenszel common odds ratio and the Breslow-Day test.

## Imputation

Because MCAR was rejected, we used multiple imputation by chained equations (MICE) [8],
which is valid under missing at random (MAR) and handles categories and numbers together.
Each variable with gaps is predicted from all the others in turn, for 10 cycles: categories
by a logistic model, with the value drawn from the predicted probabilities, and numbers by
predictive mean matching (the observed value of one of the 5 closest records), so counts
stay whole and skewed variables stay skewed. Each model is refitted on a bootstrap sample,
and 20 completed data sets are made, so the uncertainty of the filled values is kept.
Injury is used as a predictor, but its 28 unknown values are left out of every analysis.
A fixed object has no contact areas, so its partner contact count is set to 0. We checked
convergence with trace plots, compared each predictor before and after imputation
(chi-square for categories, Kolmogorov-Smirnov for numbers, per imputed set), reran the
main association measures, and masked known values to see how well they are recovered.
Results over the 20 sets are combined by Rubin's rules [9].

MAR cannot be tested against missing not at random (MNAR), so we ran a sensitivity
analysis with delta adjustment: one logistic model of injury was refitted with the
imputed partner contact areas shifted by -1 and +1 or all set to 0 or 2, and with the odds
of injury for the 28 unknown outcomes multiplied by 0.5 to 10 or all set to yes or no.
For the prediction models the imputation is refitted on the training data without the
outcome.

## Confirmatory Analysis

We wrote a test plan before testing and chose each test from its assumption checks. Our
rule: a parametric test if its assumptions hold, otherwise resampling, and a rank test only
if nothing else works. For several groups we ran an overall (omnibus) test before comparing
single groups. Chi-square tests need expected counts of at least 5 (Cochran's rule for
larger tables), otherwise Fisher's exact test or a resampled p-value. A t-test needs normal
group means. The Shapiro-Wilk test rejected normality in every group (p < 0.001) and no
transform (log, square root, Box-Cox, rank-based) fixed it, so we relied on the central
limit theorem and checked it by simulation: we made the group means equal, resampled the
data 10,000 times (bootstrap) and ran the 5% Welch test each time. It rejected 5.2% to 5.4%
of the time, and the resampled means were normal (Q-Q plots, Shapiro-Wilk W $\ge$ 0.998).
Levene's test showed unequal variances, so we used Welch's t-test and Welch's ANOVA with
Games-Howell comparisons (ordinary F rejected 20% of the time). As cross-checks we report
bootstrap confidence intervals and permutation p-values (5,000 label shuffles) for the
mean differences. Each count test has an odds ratio and phi, Cramér's V or, for ordered
variables, gamma. We used blocking to reduce variance, compared odds ratios inside
subgroups to find interactions and Simpson's paradox (Breslow-Day, Gail-Simon), repeated
the tests on the archive file, and adjusted the 14 main p-values with the Holm method. All
tests ran on each of the 20 imputed sets and were pooled (Rubin's rules, the D2 rule for
chi-square statistics, the median p for exact and permutation tests).

## Features and Dimension Reduction

We first split the records 80/20 with stratification by injury (seed 411). Every step that
learns from data used the training part only; the missing values were filled again with chained
equations fitted on the training records without the outcome (5 sets), and the test records
were filled with those models. New features came from the earlier findings: crash partner,
road type in four groups, company (Waymo, Zoox, other), flags for 2 or more contact areas of
the ADS and of the partner, a night flag (9 p.m. to 3 a.m.), vehicle age, movement and weather
groups and operator present, with a stopped flag, log speed, the old-vehicle flag and the hour
as sine and cosine as alternatives. When two features had an association of 0.7 or more
(Cramér's V, correlation ratio or Spearman correlation) we kept the one with the stronger link
to injury, except that company stays and night replaces the hour sine and cosine; generalized
VIF checked the rest. Each column got its own scaling, fitted on the training set: dummies stay
0/1, vehicle age is a z-score, and skewed speed is logged before the z-score (robust scaling by
median and IQR keeps the skew). For models with a penalty all columns are z-scored inside each
cross-validation fold. Feature selection had two stages. The filter used chi-square and ANOVA F
tests (Holm-adjusted) and mutual information compared with its chance level (the 95th
percentile with shuffled injury labels), and would remove columns with almost no variance. The
wrapper then worked only on the survivors, with company forced in: backward elimination by AIC
and by BIC, and recursive feature elimination with cross-validation (RFECV, AUC), repeated in
the 5 imputed sets and in 5 folds. We kept features chosen by at least two wrappers, and company
as a confounder. As a secondary check we ran Boruta [10], which adds a shuffled
"shadow" copy of every column, fits a random forest (depth 5, balanced class weights) and
confirms a column only if it beats the best shadow in more of 100 rounds than chance allows
(alpha 0.05); we ran it on all candidates in the 5 imputed sets. It did not change the
selection, but we state where it disagrees. To measure this honestly we used nested cross-validation: 5 outer folds repeated 3 times only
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
