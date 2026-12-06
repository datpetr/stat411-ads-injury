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
\caption{Do the results hold in other crashes? Odds ratios of injury in the current file (dots)
and in the archive file (rings), with 95\% intervals.}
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

**Dimension reduction.** We reduced the 13 selected columns, refitting inside each of 15
cross-validation folds. The first two principal components explain 15% and 12% of the
variance; parallel analysis keeps 6 components (the 80% rule would keep 9). PC1 mostly
measures contact areas of both vehicles and Zoox, which occur together, not injury. FAMD (PCA
for mixed data) keeps 8 dimensions. Neither helps prediction: cross-validated AUC is 0.68 for
both, against 0.695 for logistic regression on all 13 columns, and 0.61 for the first two
components. LDA, one supervised axis, gives 0.705 (SD 0.035), the same as the plain model; it
is built mainly from vulnerable road user and partner contact 2+. t-SNE and UMAP on a Gower
distance keep local neighbourhoods better than two components (trustworthiness 0.97 for
t-SNE with perplexity 30, 0.96 for UMAP, against 0.91 for PCA), but in the maps
(\fref{fig:dr}) injured crashes do not form their own region (silhouette about 0). The 1,372
records hold only 238 distinct profiles, so the maps show clumps of identical crashes, and
distances between clumps carry no meaning. We therefore use the original columns in the models,
LDA as one extra input, and the maps only as pictures. Kernel PCA and MDS were not run, because
no linear reduction beat the original columns.

\begin{figure*}[t]
\centering
\includegraphics[width=\textwidth]{figures/r_dimred.png}
\caption{t-SNE of the training records on the Gower distance for four perplexities. One dot
is one distinct profile; its size is the number of records and its colour the share injured.}
\label{fig:dr}
\end{figure*}

## Models and Evaluation

**Assumptions.** Linearity of the log-odds failed for total contact areas (linear against
groups p = 0.002): injury shares were 10.8%, 9.0% and 29.3% for 0-1, 2 and 3+ areas, a jump
rather than a line. We therefore used three bands, which also raised the selected model's
cross-validated AUC from 0.716 to 0.733. Vehicle age (p = 0.97) and hour (spline p = 0.996)
were linear. In the all-features set, backing or parking manoeuvres had no injury (0 of 31),
so the coefficient diverged; Firth's correction gave a finite odds ratio of 0.14. The selected
model had no such problem, no collinearity (GVIF at most 1.43 on the square-root scale) and a
good fit (Hosmer-Lemeshow p = 0.46). Only one record moved a coefficient by more than one
standard error. In this model every link kept its EDA direction (vulnerable road user OR 6.0,
parking 0.11, night 1.74, 3+ areas 6.6).

| Model | AUC | Sens. | Spec. | $\kappa$ | Slope |
|:------|----:|----:|----:|----:|----:|
| Logistic, selected | 0.733 | 0.59 | 0.75 | 0.19 | 0.83 |
| Logistic, all | 0.746 | 0.61 | 0.73 | 0.18 | 0.75 |
| Logistic, PCA | 0.730 | 0.68 | 0.63 | 0.14 | 0.97 |
| Ridge | 0.743 | 0.60 | 0.73 | 0.18 | 1.04 |
| Lasso | 0.745 | 0.63 | 0.72 | 0.19 | 1.02 |
| Elastic Net | 0.745 | 0.64 | 0.72 | 0.19 | 1.02 |
| Logistic, all, SMOTE-NC | 0.730 | 0.78 | 0.52 | 0.11 | 0.52 |
| Logistic, all, ROSE | 0.739 | 0.67 | 0.67 | 0.17 | 0.64 |
| Logistic, all, weights | 0.740 | 0.62 | 0.73 | 0.19 | 0.72 |

: Nested cross-validation on the training set (means over 15 outer folds); sens./spec. at the Youden threshold chosen in the inner folds; slope: calibration slope (ideal 1); penalized models use all features {#tbl:cv}

**Penalized and balanced models.** All models ranked records about equally well (AUC 0.70 to
0.75, \tref{tbl:cv}). Ridge, Lasso and Elastic Net did not raise the AUC, but corrected the
overfitting of the all-features model: their calibration slope was about 1.0 against 0.75
(Holm p = 0.03). Balancing gave no gain in AUC, kappa or F1 for any model after the Holm
correction. With the threshold tuned (about 0.12), the imbalanced models already found about
60% of injuries; class weights only moved the threshold. SMOTE-NC raised sensitivity to about
0.78 but lowered specificity to 0.52. All balancing made the predicted risks too high
(calibration intercept -1.4 to -2.2, Brier score 0.13 to 0.22 against 0.08).

| Model | AUC | Sens. | Spec. | $\kappa$ | F1 | Slope |
|:------|----:|----:|----:|----:|----:|----:|
| Logistic, selected | 0.687 | 0.50 | 0.75 | 0.14 | 0.27 | 0.59 |
| Logistic, all | 0.657 | 0.42 | 0.79 | 0.13 | 0.26 | 0.55 |
| Logistic, PCA | 0.623 | 0.47 | 0.69 | 0.08 | 0.23 | 0.53 |
| Ridge | 0.658 | 0.47 | 0.76 | 0.14 | 0.27 | 0.67 |
| Lasso | 0.660 | 0.44 | 0.76 | 0.13 | 0.26 | 0.65 |
| Elastic Net | 0.660 | 0.47 | 0.76 | 0.14 | 0.27 | 0.67 |
| Selected, SMOTE-N | 0.660 | 0.44 | 0.76 | 0.12 | 0.25 | 0.53 |
| Selected, ROSE | 0.687 | 0.53 | 0.72 | 0.14 | 0.27 | 0.64 |
| Selected, weights | 0.670 | 0.50 | 0.75 | 0.14 | 0.27 | 0.59 |

: Test set (344 records, 36 injuries), scored once with the settings and thresholds fixed on the training set; first six rows imbalanced; SMOTE-N is SMOTE-NC for categorical inputs only {#tbl:test}

**Test set.** We refitted all 24 versions on the whole training part, saved their settings
and thresholds, and then scored the test set once (\tref{tbl:test}). The selected logistic
model ranked best (AUC 0.687, DeLong interval 0.594 to 0.780) and found 18 of 36 injuries
(sensitivity 0.50, 0.34 to 0.66) at specificity 0.75. No model differed from it in AUC
(DeLong, Holm p = 1.0 for all 23). Balancing changed the labels only with SMOTE-NC on the
larger input sets and with ROSE on PCA (McNemar, Holm p < 0.001). With all features, SMOTE-NC
traded specificity (0.36 to 0.38) for sensitivity (0.75 to 0.78), as did ROSE on PCA (0.36
and 0.78); SMOTE-NC on PCA lowered specificity to 0.56 with no gain in sensitivity (0.50). Accuracy (0.66 to 0.75 for the
imbalanced models) is not informative here, since labelling every crash "no injury" gives
0.90. Test AUCs were below the cross-validated means, by 0.05 for the selected model and by
0.08 to 0.11 for the models with more inputs, so those models overfitted a little; 19 of 24
stayed within two cross-validation SDs. The average predicted risk was right (calibration
intercept about 0), but the predictions were too spread out (slope 0.53 to 0.67). Firth's
estimates did not change the all-features AUC (0.660). On the archive file (1,457 records,
139 injuries) the imbalanced models reached AUC 0.68 to 0.70, but overstated the risk
(intercept -0.45 to -0.78), as expected under other reporting rules.

**Interpretation.** The coefficients agree with the EDA and the tests. Vulnerable road users
(OR 6.0, 2.0 to 17.5) and three or more contact areas (6.6, 3.4 to 12.6) raise the odds of
a reported injury; parking places (0.11) and heavy vehicles (0.25) lower them; night raises
them (1.74), but only in this file. Zoox has lower odds (0.29) only with the other features
fixed, so company acts as a confounder. Ridge, Lasso and Elastic Net give the same signs.
Of the assumptions, independence, collinearity, influence and overall fit held; linearity
failed for contact areas and was fixed with bands; separation was handled with Firth's
correction; the all-features model had too few events per parameter (6.8), which
penalization fixed in the cross-validation; and calibration on new data held only on
average.
