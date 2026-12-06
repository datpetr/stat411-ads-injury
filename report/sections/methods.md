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
selection, but we state where it disagrees. For dimension reduction we used PCA on the
z-scored columns and FAMD (PCA for mixed data), with the number of components chosen by
parallel analysis, and LDA (one supervised axis). Each was refitted inside every training fold
(5 folds repeated 3 times) and judged by the cross-validated AUC of a logistic model on its
components. t-SNE and UMAP, on a Gower distance, serve only as pictures; we tuned perplexity
and neighbours by trustworthiness, the share of near neighbours that a map keeps. Models are
compared by AUC with the corrected resampled t-test [7].

## Modelling and Evaluation

We fitted binary logistic regression on the training part (no machine learning models).
The fit used Firth's penalized likelihood where a level has almost no injuries (separation),
and the 5 imputed sets were pooled by Rubin's rules. We checked linearity of the log-odds
for the one numeric feature (Box-Tidwell, a spline and age bands, by likelihood-ratio
tests), separation, collinearity (generalized VIF) and influence (Cook's distance and
leave-one-out DFBETAS). We tested each coefficient (Wald t-test and likelihood-ratio test
of the column) and the whole model against the intercept-only model, and judged the fit by
the deviance and Pearson chi-square over covariate patterns (with bootstrap p-values,
because the cells are small), Hosmer-Lemeshow, Stukel, observed against expected injuries
in every level with out-of-fold risks, residuals by pattern, McFadden and Nagelkerke
$R^2$, and the likelihood-ratio test of terms left out. Models were scored by nested
cross-validation: 5 folds repeated 3 times (seed 411) only score, and every choice is made
in 5 inner folds of the outer training part; all columns are z-scored, and resampling is
applied, inside the training part. Each imputed set ran separately and the fold scores
were averaged. Ridge, Lasso and Elastic Net were tuned on log-loss (penalty on a log grid
of 25 values, l1 ratio 0.1 to 0.9), with the best value and the one-standard-error value.
Because 10% of the crashes are injuries, we compared the imbalanced fit with class weights
(cost-sensitive learning), SMOTE-NC and ROSE for the plain logistic model and for each
penalty; the inner folds chose the penalty and the sampling ratio by AUC, and the label
threshold by Youden's J. Scores were AUC, log-loss, Brier score, calibration slope,
sensitivity, specificity, kappa and F1; models were compared with the corrected resampled
t-test [7] and labels with McNemar's test, both adjusted by Holm. We fixed a rule for the
final model before opening the test set (lowest cross-validated log-loss among the
full-set penalized models without balancing, ties to Ridge). To cover all features,
selected features and reduced dimensions, logistic models on all candidates, on the
selected columns and on the PCA and FAMD components were scored in the same folds; the best
plain logistic model is the one with the lowest cross-validated log-loss (the fewest columns
when AUCs are within one standard deviation). Finally we refit the models on the whole
training part, fix every setting, and score the test part once, with the final model
compared with the others and not replaced by them. Metrics are AUC (DeLong intervals),
sensitivity and specificity (Wilson intervals), kappa, F1, balanced accuracy and Brier score
(bootstrap intervals); AUCs are compared by the paired DeLong test and labels by McNemar's
test, both adjusted by Holm. We then read each coefficient against the exploratory and
confirmatory results and list which assumptions held. As an extra check we score the
archive file with the same settings.

## Software and Computing

All analysis was done in Python 3.14 (primary tool; no other statistics software was used):
pandas and NumPy for data, SciPy and statsmodels for tests and logistic models, scikit-learn
1.9 for penalized models, cross-validation, PCA and LDA, imbalanced-learn for SMOTE-NC,
umap-learn and Boruta for the selection and dimension-reduction checks, and Matplotlib for
figures. We wrote the Firth fit, MICE, FAMD, ROSE, DeLong and McNemar steps ourselves in Python.
Code ran as scripts and Jupyter notebooks with seed 411. Everything ran on one laptop (Lenovo,
AMD Ryzen 5 4600H with 6 cores and 12 threads, 14 GB of memory, Linux); the longest run, the
nested cross-validation of the penalized models, took about 14 minutes on 12 threads.
