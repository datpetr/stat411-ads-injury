# Results

## Data Cleaning

\tref{tbl:clean} lists the cleaning steps in the order we did them. After them, 1,744 records
remain and injury status is known for 1,716; 178 of these (10.4%) report an injury, so the
data are *imbalanced*.

| Step | What we did | Result |
|:----------|:----------------------|:-----------------------|
| 1. Versions | kept the latest version of each report | 1,792 to 1,745 rows; the 47 older versions would count crashes twice (updates changed injury for 7 crashes, 5 from no to yes) |
| 2. Scope | reports with ADS engaged | all 1,745 |
| 3. Duplicates | one record per crash ID and vehicle ID | 1,744 (one vehicle was reported by its operator and its manufacturer) |
| 4. Identical rows | looked at values, not only IDs | 479 records with the same values in all 13 columns and 8 pairs at the same month, time and city have different IDs: separate crashes, kept |
| 5. Outcome | yes = minor to fatal injury; no = none or property damage; unknown = missing | 1,716 known, 28 unknown |
| 6. Labels and values | lower case; checked variants and impossible values | no variants, repeated IDs or impossible values |
| 7. Contact areas | "Unknown" is not 0 | 129 counts changed from 0 to missing |
| 8. Vehicle age | model year is sold the autumn before | 18 vehicles with age -1 set to 0 |
| 9. Movement and speed | read the narrative of the 32 records where they disagree [3] | 28 plausible (braking, creeping, yielding); 3 wrong movement labels corrected |
| 10. Weather | one variable, the most severe condition | clear 1,272, cloudy 237, partly cloudy 171, rain 61, other 3 |
| 11. Columns | dropped Within ODD and month after the EDA | no link with injury (below) |

: Cleaning steps {#tbl:clean .wide}

## Missing Data Analysis

In the analysed data each of the 11 predictors has 122 missing values (7.0% of 1,744
records), and the injury status is unknown for 28 records. Only 784 records (45%) are
complete; 659 miss one value, 230 two, 61 three and 10 four, so dropping incomplete records
is not an option. Gaps do not occur together (largest phi between missing flags 0.06).

Of 132 tests of a missing flag against an observed variable, 13 have p < 0.05, against
6.6 expected by chance. Seven of them concern the partner's contact areas: their gaps sit
almost all in crashes with an "other/unknown" partner (101 of 131, Cramér's V 0.82), and so
they are also linked to speed, movement, road type, company and injury. These gaps are not MCAR, but they are explained by an observed variable
(missing at random given the crash partner), so the imputation must use the partner. The
other six links are weak (V or |r| from 0.05 to 0.16), about what chance gives, so the gaps
of the other ten predictors look MCAR. Little's test on the whole data set rejects MCAR
(chi-square 3,360.6, df 2,438, p < 0.0001). Without the partner's contact areas and injury
it does not (1,416.7, df 1,504, p = 0.95), and the contact areas with the crash partner alone
reject it strongly (827.9, df 5, p < 0.0001), so the rejection comes from these gaps, which
are MAR given the partner. Records with a gap are injured about as often as complete ones (9.5% against
11.4%, p = 0.21).

The 28 unknown injury statuses are not random either: they are more common for Zoox (9 of 93)
than for Waymo (18 of 1,441). In a logistic regression, their odds are higher for Zoox (odds
ratio 9.2, 95% interval 3.7 to 22.9), with a vulnerable road user (5.1, 1.6 to 16.5) and at
higher speed (1.4 per 10 mph). We do not fill in the outcome; these records leave the
modelling data. If all 28 were injuries, the injury share would be 11.8% instead of 10.2%.

## Exploratory Analysis

**Each variable.** Speed is zero in 50% of records and skewed (skewness 2.4), model year is 2024
in 77%, the weather is clear in 73%, and Waymo reports 83% of the crashes. The hour has two
peaks, in the afternoon and around midnight, and a low from 3 to 5 h. Contact areas are
almost always 1. Some levels are rare (fewer than 30 records: 3 road types, 8 movements, 15
companies, 1 weather), so they are joined into groups in the analysis. Only 10.4% of the
records are injuries, so accuracy alone will not do for the models.

**Links with injury and what we dropped.** We measured how strongly every variable is linked
to injury (\fref{fig:eda}a: Cramér's V for categories, |r| for numbers, with odds ratios
and permutation or Fisher p-values when expected counts were small). The crash partner is
the strongest (V = 0.24, p < 0.0001), then the contact areas, road type and model year
(0.10 to 0.11). **Within ODD** (V = 0.01; only 2 of 1,729 answers are "No"; Fisher p = 1.0)
and **month** (r = 0.02) have no link, so we dropped both. Weather (p = 0.34), movement
(p = 0.44) and speed (r = 0.00) are almost as weak, but they may matter together with other
variables, so we keep them for now and decide in the feature selection. Company shows no link with injury (p = 0.70), but we keep it as an
adjustment variable (below). Hour is not linear: injuries are more frequent at night
(21 to 2 h: 14.6% against 9.0%, odds ratio 1.73, p = 0.001), so we use it as a night flag;
we chose this band after looking at the data, so it needs a check on other data.

\begin{figure*}[t]
\centering
\includegraphics[width=0.95\textwidth]{figures/r_eda_keep_trends.pdf}
\caption{a) Strength of the link of each variable with injury; the two coloured variables have no link
and were dropped (hour is kept only as a night flag, company as an adjustment variable). b) Main
trends: odds ratio of injury with a 95\% interval against the group named above each block
(orange: more injuries, blue: fewer, grey: unclear), and the share of injured records.}
\label{fig:eda}
\end{figure*}

**Trends (\fref{fig:eda}b).** Of 41 crashes with a vulnerable road user, 49% involve an injury,
against 12% for light vehicles, 6% for fixed objects, 3% for heavy vehicles and under 1% for
other or unknown partners (odds ratio against light vehicles 6.9, interval 3.6 to 13.0).
Parking lots have almost no injuries (0.7% against 11.4% on streets; odds ratio 0.06). More
contact areas go with more injuries (2 areas on the ADS vehicle 2.3, on the partner 3.9), and
older vehicles have more injuries (19% for model years 2021 or older; logistic p = 0.0002).

**Side hit.** We also grouped the ticked areas by side; a record with several sides counts in
each, so these shares are descriptive and not tested. On the ADS vehicle the rear is hit most
often (835 of the records with known injury and areas), then the front (478); 13% and 8% of
them involve an injury. On the partner the front is hit most often (850), with 16% injured,
against 4% for its sides and 5% for its rear.

**Predictors against each other.** Some pairs are strongly linked: company and operator
present (V = 0.78), crash partner and partner contact areas (eta = 0.73; fixed objects have
none), movement and speed (0.63), road type and speed (0.51). There is no collinearity problem
(largest generalized VIF^(1/(2df)) 2.0, limit 2.2). Splitting by company, year and partner
reverses no odds ratio, so there is no Simpson's paradox. The company does hide an effect:
operator present has an odds ratio of 1.44 (0.96 to 2.15) overall, but 1.98 within company
(Mantel-Haenszel) and 2.41 among Waymo records, because companies that use an operator also
have fewer injuries. So company stays in the models. The partner changes the size of three
effects (Breslow-Day p < 0.05): operator present (0.93 with a light vehicle, 4.7 with other
partners), 2 or more ADS contact areas (4.5 and 0.44) and 2 or more partner contact areas
(4.1 and 29).

**Questions for the confirmatory analysis.** (1) Does the injury share differ between crash
partners, as the vulnerable road users in \fref{fig:eda}b suggest? (2) Do more contact areas
go with more injuries? (3) Are parking lots safer and is night riskier? (4) Are injured
crashes more often those of older vehicles? (5) Is the ADS speed linked to injury, and does
it differ between road types? The operator effect, which the company hides, is checked
together with Simpson's paradox.

## Imputation

**Before and after.** MICE filled all 1,342 missing predictor values. The trace plots show no
trend and the 20 sets mix. The distributions are practically unchanged: no category share
moves by more than 0.26 percentage points (movement "stopped" 43.5% to 43.3%), the means and
standard deviations stay the same (speed 6.49 to 6.39 mph, SD 11.1 in both), and no test finds a
difference (median p at least 0.94). The links found in the EDA also stay: crash partner against
injury V 0.24 before and 0.23 after, company against operator 0.72 and 0.71, partner against
partner contact areas eta 0.73 in both, and vulnerable road users are injured in 49% and 48%
of crashes. On masked known values MICE is right about as often as the most common level
(crash partner 64% against 68%, movement 49% against 37%), as expected for a method that
draws plausible values instead of the most likely one.

**Does the mechanism matter?** MAR cannot be tested against MNAR, so we moved the imputed
values on purpose and refitted one logistic model (\fref{fig:sens}). Partner contact areas
were shifted by -1 and +1 or all set to 0 or 2, and the odds of injury for the 28 unknown
outcomes were multiplied by 0.5 to 10 or all set to yes or no. The conclusions stay the same
in every scenario: the odds ratio of vulnerable road users is 8.5 under MAR and 7.2 to 9.1
otherwise, parking lots about 0.1, and 2 or more contact areas of the ADS (2.2 to 3.6) and of
the partner (2.3 to 4.6) stay significant. Operator present stays non-significant (1.2 to 1.8)
and night borderline (p 0.04 to 0.06). Using only complete records would change more than any
scenario: no injury in parking lots, and the model-year effect would reverse. So we treat the
gaps as MAR, impute with MICE, and use the 20 sets (pooled by Rubin's rules) in the tests.

\begin{figure*}[t]
\centering
\includegraphics[width=0.95\textwidth]{figures/r_mice_sensitivity.pdf}
\caption{Does the missing-data mechanism change the answer? Odds ratio of injury under MAR (dot,
95\% interval) and the range of the 10 MNAR scenarios (grey band); the diamond uses complete
records only (not estimable for parking lots, which have no injury among them). Right: the
number of the 12 imputed scenarios in which the link is significant.}
\label{fig:sens}
\end{figure*}

## Confirmatory Analysis

**Assumptions.** Each record is a different vehicle in a different crash. Records ordered by
report show only mild dependence (Durbin-Watson 1.93; runs test p = 0.013), and standard errors
clustered by company did not change the results, except for the operator. All chi-square
tables met the expected-count rule. Model year and speed are not normal in any group
(Shapiro-Wilk p < 0.001) and no transform fixed it, but the central limit theorem holds:
with equal means the Welch tests rejected 5.2% to 5.4% of the time and the resampled means
were normal. Moving speed has very unequal variances between road groups (SD ratio 5.8, Levene
p < 0.001; ordinary F rejected 20% of the time), so we used Welch's ANOVA with Games-Howell
comparisons. All tests ran on the 20 imputed sets and were pooled; 14 main p-values were
adjusted with the Holm method (\tref{tbl:tests}).

| Question and test | Effect (95% interval) | Strength | Holm p | Archive |
|:------------------|:----------------------|:---------|-------:|:--------|
| Q1 crash partner, 5 groups, chi-sq. 94.6 | | V 0.23 | <0.0001 | yes |
| Vulnerable road user vs light vehicle | OR 6.7 (3.6 to 12.7) | phi 0.19 | <0.0001 | yes |
| Heavy vehicle vs light vehicle | OR 0.27 (0.12 to 0.57) | phi 0.10 | 0.002 | p 0.06 |
| Fixed object vs light vehicle | OR 0.44 (0.20 to 0.97) | phi 0.06 | 0.11 | no |
| Other/unknown vs light vehicle | OR 0.06 (0.01 to 0.47) | phi 0.11 | 0.001 | no |
| Q2 ADS contact areas 2+ vs 0-1 | OR 2.7 (1.6 to 4.5) | phi 0.09 | 0.002 | yes |
| Partner contact areas 2+ vs 0-1 | OR 4.5 (2.5 to 8.1) | phi 0.14 | <0.0001 | yes |
| Partner contact areas, trend 0, 1, 2+ | | gamma 0.09 | 0.44 | yes$^a$ |
| Q3 road group, 4 groups, chi-sq. 15.7 | | V 0.10 | 0.009 | yes |
| Parking lot vs other roads | OR 0.07 (0.01 to 0.47) | phi 0.10 | 0.001 | yes |
| Night (21 to 2 h) vs day | OR 1.69 (1.19 to 2.40) | phi 0.08 | 0.017 | no |
| Q4 model year, Welch t | -0.31 years (-0.55 to -0.08) | g -0.28 | 0.036 | yes |
| Q5 speed, injured vs not, Welch t | +0.3 mph (-1.4 to 2.0) | g 0.03 | 0.72 | null in both |
| Moving speed by road, Welch ANOVA 47.6 | | $\eta^2$ 0.28 | <0.0001 | yes |

: Confirmatory tests (pooled over the 20 imputed sets, Holm-adjusted); "Archive": same direction and Holm p < 0.05 in the archive file; $^a$ significant there, not here {#tbl:tests .wide}

**Results.** The tests confirm the figures. Crashes with a vulnerable road user involve an
injury far more often than crashes with light vehicles (49% against 9%; Holm p < 0.0001), and
crashes with heavy vehicles less often (p = 0.002). Parking lots are much safer than other
roads (OR 0.07, p = 0.001). With 2 or more contact areas of the ADS or of the partner an
injury is more common (OR 2.7 and 4.5), but a trend over 0, 1 and 2+ partner areas is not
significant, because crashes with no partner contact are not the safest. Injured crashes involve
slightly older vehicles (0.31 model years, Welch t, p = 0.036); bootstrap interval and
permutation p (0.010) agree. Speed shows no link with injury (Welch t, p = 0.72, log scale
0.96): the test could detect 2.4 mph and the difference found is 0.3 mph. Speed does differ
by road type (Welch ANOVA, p < 0.0001): parking lots are 7 mph slower than streets and
intersections, and other roads 28 mph faster (Games-Howell, all p < 0.0001). The odds ratios
are large, while phi and V look small because they cannot get near 1 when only 10% of records
are injuries.

**Confounding and interactions.** We split each result by company, crash partner and year
(Cochran-Mantel-Haenszel, Breslow-Day and Gail-Simon tests): no odds ratio changed direction
(Gail-Simon p $\ge$ 0.065), so there is no Simpson's paradox. Vulnerable road users (7.2 by
company) and partner contact areas (4.3 by partner) are stable. The operator effect is hidden
by the company: crude OR 1.33 (0.89 to 1.99), 1.93 (1.13 to 3.31) within company (p = 0.014); it
also depends on the partner (0.90 with light vehicles, 3.76 with others; p = 0.001), and ADS
contact areas matter with light vehicles (OR 4.3) but not with others (0.4; p = 0.010). The
model-year difference exists in the other companies (-1.59 years, p = 0.009) but not in Waymo
(-0.07 years, p = 0.44), and night is linked to injury in Waymo (OR 1.85) but not in the other
companies (0.88).

**Replication and robustness.** We chose these questions after looking at the same data, so we
repeated them on the archive file (1,466 other crashes, 2021 to 2025; \fref{fig:rep}). Eight of
the 14 tests replicated with the same direction and similar size, including vulnerable road
users (OR 5.5), parking lots (0.18) and model year (-0.57 years). Night did not (OR 0.92,
p = 0.70) and is therefore only an exploratory finding. Heavy vehicles keep their direction
(OR 0.25, p = 0.06 after Holm), but the very low odds of other/unknown partners (0.06) are
specific to the current file (0.64 in the archive). On the 773 complete records the directions
stay, but fewer results are significant (88 injuries), and model year is significant only if
all 28 unknown injuries were injured. These are associations among reported crashes, not causes.

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/r_replication.pdf}
\caption{Do the results hold in other crashes? Odds ratios of injury in the current reports (dots)
and in the older 2021-2025 archive (rings), with 95\% intervals. ``Yes'': same direction and Holm
p < 0.05 in the archive.}
\label{fig:rep}
\end{figure}

## Features and Dimension Reduction

**New features and scaling.** The training part has 1,372 records (142 injuries) and the test
part 344 (36 injuries). The redundancy check removed stopped and log speed (they repeat the
movement group), the old-vehicle flag (repeats vehicle age) and the hour sine and cosine (the
night flag replaces them), and ten candidates remained (generalized VIF at most 1.15 on the
square-root scale). Each column was scaled by its own rule. Dummies stay 0/1. Vehicle age
(skew 2.3) is a z-score: the log scale removes the skew ($-0.22$) but does not improve the fit
(AUC 0.70 for the z-score, the robust scale and the log scale), and robust scaling by median
and IQR leaves the skew unchanged. Speed, which is zero for half of the vehicles, is logged
first (skew 2.4 to 0.7). Scaling does not change a plain logistic regression, but it matters
with a penalty: Lasso with a strong penalty had an AUC of 0.50 on unscaled columns and 0.67
when all columns were z-scored, so the penalized models z-score every column inside each fold.

| Feature | Filter | AIC | BIC | RFECV | Kept | Boruta |
|:--------|:------:|:---:|:---:|:-----:|:----:|:------:|
| Crash partner | yes | yes | yes | yes | yes | 5/5 |
| Partner contact 2+ | yes | yes | yes | yes | yes | 5/5 |
| Company group (fixed) | - | yes | yes | yes | yes | 0/5 |
| Road group | yes | yes | no | yes | yes | 5/5 |
| ADS contact 2+ | MI | yes | no | yes | yes | 0/5 |
| Night | MI | yes | no | yes | yes | 0/5 |
| Vehicle age | MI | yes | no | yes | yes | 5/5 |
| Operator present | no | - | - | - | no | 0/5 |
| Movement group | no | - | - | - | no | 0/5 |
| Weather group | no | - | - | - | no | 0/5 |

: Feature selection on the training set; Filter: chi-square or ANOVA F (Holm p < 0.05), "MI" = only mutual information above chance; wrappers saw only the filter survivors; "Kept": chosen by at least two wrappers, or fixed; Boruta (secondary check, run on all ten candidates): number of the 5 imputed sets in which it confirmed the feature {#tbl:select .wide}

**Selection.** The filter kept crash partner, partner contact 2+ and road group by
chi-square and ANOVA F (Holm p $\le$ 0.014), and mutual information above its chance level
added ADS contact 2+, night and vehicle age; weather, movement and operator showed no link
(\tref{tbl:select}). The wrappers, which saw only these features and company, kept all seven
in at least two of three methods. BIC alone chose only crash partner, company and partner
contact, and it dropped road group, ADS contact, night and age in most imputed sets, so those
four are weaker than the first three. Boruta, our secondary check, confirmed crash partner,
road group, partner contact and vehicle age in all five imputed sets, and confirmed nothing
else. We kept three features that it did not confirm, for different reasons. Company is a
confounder: it hides the operator effect (odds ratio 1.33 crude, 1.93 within company), and a
forest looks only at what a column adds to prediction, so it cannot see that role. ADS contact
2+ is a rare flag (6% of the records), which gives a forest little to split on, yet it was
replicated in the archive file (odds ratio 2.7 and 2.3) and chosen by AIC and RFECV; in set 1
Boruta ranked it third, just behind the confirmed columns. Night is the weakest case: AIC and
RFECV keep it and the current file supports it (odds ratio 1.69), but BIC and Boruta reject it
and the archive file does not replicate it. We kept it as an exploratory feature, and the
models compare the full set with a set without ADS contact and night. The selected model has 13 columns and 10.9 events per
column (6.8 for all candidates), no collinearity (GVIF 1.19), a linear log-odds in vehicle age
(Box-Tidwell p = 0.54) and no influential record (largest Cook's distance 0.09). Operator
present is not a model feature: its effect appears only inside a company and depends on the
partner, so it stays a confounding check (see the confirmatory analysis).

**Dimension reduction.** We asked whether fewer dimensions could replace the 13 selected
columns, refitting each reduction inside the 15 cross-validation folds. Parallel analysis keeps
6 principal components and 8 FAMD (factor analysis of mixed data) dimensions. The first two
components explain 15% and 12% of the variance (\fref{fig:pca}), and PC1 mainly reflects contact areas of both
vehicles and Zoox, which occur together. Mean cross-validated AUC was 0.68 for the retained
PCA or FAMD components and 0.61 for the first two, against 0.695 for logistic regression on the
13 columns. LDA, a single supervised axis driven mainly by vulnerable road user and partner
contact 2+, gave 0.705 (SD 0.035), a difference well within the variation between folds.

\begin{figure}[!htbp]
\centering
\includegraphics[width=\columnwidth]{figures/r_pca.png}
\caption{First two principal components of the training records. A dot collects the records at one
position; its area grows with their number and its colour gives the share injured.}
\label{fig:pca}
\end{figure}

As visualizations, t-SNE (perplexity 15; 5 to 50 tried) and UMAP preserve local neighbourhoods
better than the first two principal components (trustworthiness 0.97, 0.96 and 0.91). This is
measured on the Gower distance that t-SNE and UMAP are built from and PCA is not, which favours
them. No map separates the outcome (silhouette by injury between -0.05 and 0.07;
\fref{fig:dr}). The 1,372 records form only 238 distinct profiles, so the maps show clumps of
identical records, and distances between clumps should not be interpreted. We therefore model
the original columns, add the LDA score as one extra input, and use the maps only for
description. Kernel PCA and MDS were not run.

\begin{figure}[!htbp]
\centering
\includegraphics[width=\columnwidth]{figures/r_dimred.png}
\caption{t-SNE of the training records on the Gower distance for four perplexities; dots and colours
as in the PCA map.}
\label{fig:dr}
\end{figure}

## Models and Evaluation

**Assumptions and fit.** We fitted binary logistic regression on the 13 columns of the
selected features. One assumption failed: separation. Parking lots hold 1 injury in 125
records, and in 2 of the 5 imputed sets the ordinary fit diverged (odds ratio 0.00, interval
0 to infinity). Firth's penalized likelihood gave a finite estimate (odds ratio 0.09, 0.01 to
1.27), and we used it for all odds ratios. The other assumptions held. Vehicle age was
linear on the log-odds (Box-Tidwell p = 0.54, spline p = 0.84, five age bands p = 0.81), the
generalized VIF was 1.19, and the largest Cook's distance was 0.05; four injured records
moved a coefficient by more than half a standard error, and without them only the small
cells changed (partner "other/unknown", parking), in the same direction. The model was
significant (likelihood-ratio 145.1 on 13 df, p < 0.001; McFadden $R^2$ 0.13), and every
main feature had a significant Wald or likelihood-ratio test. The fit tests did not reject
it: deviance and Pearson chi-square by covariate pattern (238 patterns, bootstrap p = 0.38
and 0.45), Hosmer-Lemeshow (p = 0.72) and Stukel (p = 0.37). Observed and expected injuries
agreed within one standard error in all 23 levels (out-of-fold risks), and 12 of 238
patterns (5%) had a Pearson residual above 2. Speed, operator and movement added a little
when put back (raw p 0.01 to 0.06), but not after the Holm correction. The in-sample AUC
was 0.73 and the out-of-fold AUC 0.70 (\tref{tbl:or}).

| Feature | Odds ratio | 95% interval |
|:--------|----:|:----------|
| Vulnerable road user | 11.1 | 4.8 to 25.6 |
| Partner contact areas 2+ | 3.5 | 1.4 to 8.6 |
| ADS contact areas 2+ | 3.2 | 1.4 to 7.1 |
| Night | 1.43 | 0.94 to 2.17 |
| Vehicle age (per year) | 1.18 | 1.01 to 1.38 |
| Heavy vehicle | 0.33 | 0.14 to 0.73 |
| Partner "other/unknown" | 0.10 | 0.02 to 0.50 |
| Parking lot | 0.09 | 0.01 to 1.27 |
| Zoox | 0.23 | 0.07 to 0.77 |

: Odds ratios of injury, Firth fit pooled over the 5 imputed sets (reference: light vehicle, street, Waymo) {#tbl:or}

**Input sets and penalties.** We scored every model by nested cross-validation on the
training set (15 outer folds; \tref{tbl:cv}). The full set (AUC 0.703) did not differ
significantly from the set of three features chosen by BIC (0.679) or from the full set
without ADS contact and night (0.682; corrected t-test, Holm p = 0.30 for both), although the
likelihood-ratio tests favour its extra columns (ADS contact p = 0.003, night p = 0.017, vehicle age p = 0.003, road group
p < 0.001). Ridge, Lasso and Elastic Net did not raise the AUC (0.703 to 0.705), but they removed the
overconfidence of the plain fit: the calibration slope rose from 0.79 to 0.95 to 0.99, and the log-loss
fell from 0.305 to 0.300 (not significant, raw p 0.27 to 0.30). Lasso kept 12.3 of the 13
columns on average, so no column was dead weight; Elastic Net chose the lowest l1 ratio
(0.1), like Ridge, and adding the three rejected candidate features (weather, movement and operator
present) gave no gain (AUC 0.703 to 0.707). The LDA axis is a linear mix of the same 13 columns, so adding it
cannot add information; alone it scored 0.705.

| Model | AUC (SD) | Log-loss | Brier | Slope |
|:------|----:|----:|----:|----:|
| Logistic, full set | 0.703 (0.033) | 0.305 | 0.086 | 0.79 |
| Logistic, without ADS contact and night | 0.682 (0.028) | 0.306 | 0.086 | 0.80 |
| Logistic, BIC set (3 features) | 0.679 (0.033) | 0.310 | 0.086 | 0.88 |
| Ridge | 0.705 (0.033) | 0.300 | 0.085 | 0.99 |
| Lasso | 0.703 (0.033) | 0.301 | 0.086 | 0.95 |
| Elastic Net | 0.704 (0.033) | 0.300 | 0.085 | 0.98 |

: Nested cross-validation on the training set (means over 15 outer folds and 5 imputed sets); penalties chosen on log-loss in the inner folds; Slope: calibration slope (ideal 1); Ridge, Lasso and Elastic Net use the full set {#tbl:cv}

**Balanced and imbalanced models.** We compared the original data with class weights
(cost-sensitive learning), SMOTE-NC and ROSE for the plain logistic model and for each
penalty, again in nested cross-validation (\tref{tbl:bal}; the inner folds chose the penalty and the
sampling ratio by AUC and the label threshold by Youden's J). No version raised the AUC (0.70 for all 16 fits; Holm p = 1.0 for
every comparison with the imbalanced fit), as expected, since resampling changes the
operating point and not the order of the risks. Balancing did make the predicted risks too high: the Brier score
rose from 0.086 to 0.10 (SMOTE-NC), 0.12 to 0.13 (ROSE) and 0.21 (class weights). At the default threshold of 0.5 the
imbalanced fit called almost no crash an injury (sensitivity 0.06 to 0.11); with the threshold tuned, it found about
60% of the injuries at a specificity of about 60%, and every version gave the same balanced accuracy
(0.61 to 0.63), kappa (0.09 to 0.12) and F1 (0.24 to 0.26). SMOTE-NC moved the labels toward
sensitivity (0.73 to 0.76, specificity about 0.50) and ROSE toward specificity
(0.62 to 0.66). McNemar's test found different label errors for 8 of 12 comparisons
(Holm p < 0.05), but the versions label 36% to 53% of crashes as injuries, so they differ
in operating point and not in quality.

| Model | AUC | Brier | Sens. | Spec. | $\kappa$ | F1 |
|:------|----:|----:|----:|----:|----:|----:|
| Logistic, imbalanced | 0.703 | 0.086 | 0.63 | 0.59 | 0.10 | 0.25 |
| Logistic, class weights | 0.700 | 0.209 | 0.63 | 0.58 | 0.10 | 0.24 |
| Logistic, SMOTE-NC | 0.704 | 0.103 | 0.76 | 0.49 | 0.09 | 0.25 |
| Logistic, ROSE | 0.701 | 0.133 | 0.62 | 0.62 | 0.11 | 0.26 |
| Ridge, imbalanced | 0.702 | 0.086 | 0.61 | 0.61 | 0.10 | 0.25 |
| Ridge, class weights | 0.703 | 0.211 | 0.61 | 0.61 | 0.10 | 0.25 |
| Ridge, SMOTE-NC | 0.700 | 0.099 | 0.73 | 0.51 | 0.09 | 0.24 |
| Ridge, ROSE | 0.702 | 0.127 | 0.57 | 0.66 | 0.12 | 0.26 |

: Balanced against imbalanced fits, full set, nested cross-validation (means over 15 outer folds and 5 imputed sets); sens., spec., $\kappa$ and F1 at the Youden threshold chosen in the inner folds; Lasso and Elastic Net behave like Ridge {#tbl:bal}

**Choice of the final model.** Before opening the test set we fixed a rule: among the full-set
penalized models without balancing, take the lowest cross-validated log-loss, and prefer
Ridge if the differences are below 0.0005. Ridge, Elastic Net and Lasso were tied (0.3002,
0.3003 and 0.3006), so the final model is Ridge with all 13 columns (AUC 0.705, Brier 0.085,
calibration slope 0.99). Class weights, SMOTE-NC and ROSE are reported, but not used.

**Test set.** We fixed every setting on the training records, then scored the 344 test
records (36 injuries) once (\tref{tbl:test}). The final model reached an AUC of 0.66 (95%
interval 0.56 to 0.75), a sensitivity of 0.50 (0.35 to 0.65) and a specificity of 0.72 (0.67
to 0.77), kappa 0.12, F1 0.26 and a calibration slope of 0.67. This is 1.4 standard deviations
below the cross-validated AUC of 0.705, but the interval contains it, and with 36 injuries a
gap of this size is likely by chance. No other model differed from the final one (paired
DeLong test, Holm p = 1.0): plain logistic regression, Lasso and Elastic Net on the selected
features all had an AUC of 0.66, models on all candidate features 0.67 to 0.68, and models on
PCA and FAMD components 0.62 to 0.64. The models on all candidates call about 70% of
records injured (sensitivity 0.86, specificity 0.32), so their small AUC gain is not useful.
The three balanced versions of Ridge kept the same AUC (0.66) and only moved the labels
(McNemar, Holm p < 0.001): SMOTE-NC toward sensitivity, class weights and ROSE toward
specificity, with a Brier score of 0.10 to 0.23 against 0.091. As a check we scored the
archive file (1,299 complete records, 134 injuries) without refitting: the final model gave an
AUC of 0.71 (0.66 to 0.76), as in cross-validation, so the lower test value is probably a small-sample dip. The
calibration slope was 0.65 there as well, so the predicted risks remain too extreme on new data.

| Model | AUC (95% interval) | Sens. | Spec. | $\kappa$ | F1 | Brier | Archive AUC |
|:------|----:|----:|----:|----:|----:|----:|----:|
| Ridge, selected features (final) | 0.66 (0.56 to 0.75) | 0.50 | 0.72 | 0.12 | 0.26 | 0.091 | 0.71 |
| Logistic, selected features | 0.66 (0.56 to 0.75) | 0.50 | 0.73 | 0.13 | 0.26 | 0.091 | 0.70 |
| Lasso, selected features | 0.66 (0.57 to 0.76) | 0.50 | 0.76 | 0.15 | 0.28 | 0.091 | 0.71 |
| Elastic Net, selected features | 0.66 (0.57 to 0.76) | 0.50 | 0.73 | 0.13 | 0.26 | 0.091 | 0.71 |
| Logistic, all candidates | 0.67 (0.57 to 0.77) | 0.86 | 0.32 | 0.05 | 0.23 | 0.091 | 0.69 |
| Logistic, PCA components | 0.62 (0.53 to 0.72) | 0.53 | 0.63 | 0.07 | 0.22 | 0.093 | 0.73 |
| Logistic, FAMD components | 0.64 (0.54 to 0.74) | 0.86 | 0.32 | 0.05 | 0.22 | 0.093 | 0.72 |
| Ridge, class weights | 0.66 (0.56 to 0.75) | 0.42 | 0.81 | 0.15 | 0.27 | 0.225 | 0.71 |
| Ridge, SMOTE-NC | 0.66 (0.56 to 0.76) | 0.81 | 0.39 | 0.06 | 0.23 | 0.103 | 0.71 |
| Ridge, ROSE | 0.66 (0.56 to 0.75) | 0.42 | 0.79 | 0.14 | 0.26 | 0.105 | 0.71 |

: Scores on the 344 test records (36 injuries); labels use the threshold set on the training records; AUC interval by DeLong; "Archive AUC": same models, no refitting, on 1,299 records of the archive file {#tbl:test .wide}

**Interpretation.** The coefficients agree with the EDA and the tests. Vulnerable road users
(odds ratio 11.1) and records with 2 or more contact areas of the partner (3.5) or of the ADS
vehicle (3.2) have higher odds of a reported injury; heavy vehicles (0.33), the partner group "other/unknown" (0.10) and parking lots (0.09) have lower odds. Older
vehicles (1.18 per year) and night (1.43, interval including 1) lean toward injury, and night
is exploratory because it did not replicate in the archive file. Zoox has lower odds (0.23)
only with the other features fixed, so company acts as a confounder. Ridge, Lasso and Elastic
Net give the same signs. Of the assumptions, independence, collinearity, influence, linearity and
overall fit held; separation was fixed with Firth's correction; and the plain model's
overconfidence (calibration slope 0.79) was fixed by the penalty. Even so, the model ranks
records only modestly (AUC 0.66 on the test set, 0.70 in cross-validation and on the archive file; kappa about 0.1), and
balancing and dimension reduction cannot improve that.
