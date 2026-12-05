# Results

## Data Cleaning

Of the 1,792 rows in the file, 1,745 are the latest version of a report. The 47 older
versions were dropped: updates changed the injury status of 7 crashes (5 from no to yes), so
keeping them would count crashes twice with outdated outcomes. All 1,745 name ADS
as engaged, and 1,744 remain with one record per crash and vehicle (one vehicle was reported
by its operator and its manufacturer). Duplicates were found by NHTSA's crash and vehicle IDs,
not by values: 479 records with the same values in all 13 kept columns and 8 pairs at the
same month, time and city have different IDs, so they are separate crashes and were kept. Injury status is known for 1,716 records, and 178 of them (10.4%) report
an injury, so the data are *imbalanced*. We found no repeated IDs, impossible values or label
variants. Two codings were wrong and are corrected: 129 contact-area counts were 0 although
the areas were only marked "Unknown" (now missing), and 18 vehicles had age -1 because a
model year is sold the autumn before (now 0). Movement is recorded before the crash and speed
at the crash [3], so we read the narrative of all 32 records where the two disagree. In 28
the car was braking, creeping or yielding, so both fields are plausible; in 3 the narrative
shows a wrong movement label (for example "Stopped" at 27 mph for a car proceeding
straight), which we corrected from the narrative. Some road types and movements are very rare. Weather is always reported: clear 1,272, cloudy 237, partly cloudy
171, rain 61 and other adverse conditions 3.

## Missing Data Analysis

In the analysed data each of the 11 predictors has 122 missing values (7.0% of 1,744
records), and the injury status is unknown for 28 records. Only 784 records (45%) are
complete; 659 miss one value, 230 two, 61 three and 10 four, so dropping incomplete records
is not an option. Gaps do not occur together (largest phi between missing flags 0.06).

Of 132 tests of a missing flag against an observed variable, 13 have p < 0.05, against
6.6 expected by chance. Seven of them concern the partner's contact areas: their gaps sit
almost all in crashes with an "other/unknown" partner (101 of 131, Cramér's V 0.82), where
only "Unknown" was ticked, and so they are also linked to speed, movement, road type,
company and injury. These gaps are not MCAR, but they are explained by an observed variable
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

**Numeric variables.** Speed is zero in 51.5% of records and strongly skewed, as are model
year (92.6% are 2024 or later) and the number of ADS contact areas (\tref{tbl:numeric}). We
therefore compared injury rates across bands (\fref{fig:uni}). Speed, hour and model year
show little pattern: the rates stay between 8% and 14%, close to the overall 10.4%. Contact
areas differ: with 2 or more areas on the ADS vehicle, 23% of records (21 of 90) involve an
injury, and with 2 or more on the partner 36% (20 of 56), against 9% to 10% otherwise; with a
light vehicle as partner, 37% and 35% against 11%. The Spearman correlations are small (at
most -0.36, speed against partner contact areas, because fixed-object crashes happen at
higher speed and have no partner contact area; at most 0.10 with injury).

| Variable | No injury | Injury | Median | Skew |
|:---------|----------:|-------:|-------:|-----:|
| Speed (mph) | 6.26 | 6.74 | 0 | 2.43 |
| Model year | 2024.02 | 2023.76 | 2024 | -2.18 |
| Hour | 12.75 | 13.26 | 13 | -0.32 |
| Month | 6.63 | 6.79 | 7 | -0.13 |
| ADS contact areas | 1.05 | 1.17 | 1 | 6.01 |
| Partner contact areas | 0.87 | 1.02 | 1 | 0.10 |

: Numeric variables: mean by injury status, overall median and skew (1,716 records) {#tbl:numeric}

\begin{figure*}[t]
\centering
\includegraphics[width=0.95\textwidth]{figures/04_numeric_bands.pdf}
\caption{Numeric variables in bands. Top: number of records. Bottom: injury rate with a 95\%
interval; the dotted line is the overall rate (10.4\%).}
\label{fig:uni}
\end{figure*}

**Categorical variables.** Crash partner has the strongest link with injury
(\tref{tbl:cat}): 49% of the 43 crashes with a vulnerable road user involve
an injury, against 12% for light vehicles, 6% for fixed objects and 3% for heavy vehicles
(odds ratio against light vehicles 7.0, interval 3.8 to 13.1). Parking lots have far fewer
injuries than streets (1.4% against 11.2%; odds ratio 0.11). Movement and operator type show
no clear link; for road type, movement and operator type many expected counts are below 5,
and permutation p-values agree (0.042, 0.21, 0.25). Injury rates are similar for Waymo and
other companies (10.6% and 9.2%), but operator type mostly reflects the company (V = 0.65).

| Variable | Chi-sq. | df | p | V |
|:---------|--------:|---:|--:|--:|
| Crash partner | 100.8 | 4 | <0.0001 | 0.24 |
| Road type | 15.1 | 6 | 0.019 | 0.09 |
| Vehicle movement | 17.1 | 13 | 0.19 | 0.10 |
| Operator type | 4.7 | 4 | 0.32 | 0.05 |
| Company | 0.5 | 1 | 0.48 | 0.02 |

: Chi-square tests against injury; V is Cramér's V; company is Waymo or other {#tbl:cat}

## Imputation

MICE filled all 1,342 missing predictor values. The trace plots show no trend after the
first cycles and the 20 sets mix. The distributions are practically unchanged: no category
share moves by more than 0.26 percentage points (movement "stopped" 43.5% to 43.3%), the
means and standard deviations stay the same (speed 6.49 to 6.39 mph, SD 11.1 in both), and
no test finds a difference (median p at least 0.94). The links found in the EDA also stay:
crash partner against injury V 0.24 before and 0.23 after, company against operator 0.72
and 0.71, partner against partner contact areas eta 0.73 in both, and vulnerable road users
are injured in 49% and 48% of crashes. On masked known values MICE is right about as often
as the most common level (crash partner 64% against 68%, movement 49% against 37%), as
expected for a method that draws plausible values instead of the most likely one.

The sensitivity analysis gives the same conclusions under MAR and every MNAR scenario.
The odds ratio for vulnerable road users is 8.5 under MAR and 7.2 to 9.1 otherwise; parking
lot about 0.1; two or more contact areas of the ADS 2.2 to 3.6 and of the partner 2.3 to
4.6, all significant in every scenario. Operator presence stays non-significant (1.2 to
1.8) and night borderline (p 0.04 to 0.06). Using complete records only would change more:
parking lots would have no injury at all and the model-year effect would reverse. So we
treat the gaps as MAR and use the imputed data.

## Confirmatory Analysis

**Assumptions.** Records are independent (each is a different vehicle in a different crash).
Expected counts were too small for vulnerable road users against others (4.5), so we used
Fisher's exact test, and for road type with 7 levels, so we grouped it by meaning into 4
(parking lot or garage; street and other; intersection; highway). Model year, hour and speed
are not normal (Shapiro-Wilk p < 0.0001), and log, Yeo-Johnson and Lambert W [6] transforms
did not help, but the groups are large enough for normal means (178 and 1,538 records; model
year needs 167). We used Welch's t-test, because the groups differ in size and model year
varies more in the injury group (SD 1.44 against 1.08). The contact-area odds ratios differed
between crash partners (Breslow-Day p < 0.001), so we also tested them within light vehicles.

| Question | Test | Holm p | Effect | Strength |
|:---------|:-----|-------:|:-------|:---------|
| Crash partner, 5 groups | chi-sq. 100.8 | <0.0001 | | V 0.24 |
| Vulnerable road user vs other | Fisher | <0.0001 | OR 9.2 (5.0 to 17.1) | phi 0.20 |
| Road, 4 groups | chi-sq. 12.7 | 0.027 | | V 0.09 |
| Parking vs other roads | chi-sq. 12.5 | 0.002 | OR 0.16 (0.05 to 0.51) | phi 0.09 |
| 2+ ADS contact areas$^a$ | chi-sq. 33.9 | <0.0001 | OR 4.9 (2.7 to 8.8) | $\gamma$ 0.67 |
| 2+ partner contact areas$^a$ | chi-sq. 26.2 | <0.0001 | OR 4.5 (2.4 to 8.3) | $\gamma$ 0.65 |
| Speed 0 vs moving | chi-sq. 0.7 | 0.73 | OR 1.1 (0.8 to 1.6) | phi 0.02 |
| Model year | Welch t | 0.078 | -0.26 years (-0.48 to -0.04) | |
| Hour | Welch t | 0.73 | +0.5 hours (-0.6 to 1.6) | |
| Speed of moving vehicles | Welch t | 0.50 | +2.0 mph (-0.8 to 4.8) | |

: Confirmatory tests (12 in total, Holm-adjusted; contact areas over all records not shown); $^a$ crashes with a light vehicle; $\gamma$: gamma over 0, 1, 2+ areas {#tbl:tests .wide}

**Results.** The tests confirm the figures (\tref{tbl:tests}). Crashes with a vulnerable road
user involve an injury far more often (49% against 9%), and follow-up residuals show that
crashes with heavy vehicles involve one less often. Road type matters only through parking
places (2.0% against 11.2%). With 2 or more contact areas an injury is much more common, also
within light vehicles (37% and 35% against 11%), and a trend test over 0, 1 and 2+ areas
agrees (p < 0.001). Speed, model year and hour show no significant difference; bootstrap and
permutation tests agree, and the tests could detect differences of about 4 mph, 1.6 hours or
0.3 years. The odds ratios are large, while phi and V look small because they cannot get near
1 when only 10% of records are injuries.

**Interactions and blocking.** We split each significant two-group result by company, crash
partner, road group, stopped or moving, and year: no result changed direction in any subgroup
(Gail-Simon test) or differed in size (Breslow-Day test), so there is no Simpson's paradox.
Part of the parking effect comes from its crash partners (odds ratio 0.22 given crash partner),
and the contact-area link is stronger within companies (8.4 and 6.3). Road type as a block
reduced the spread of moving speed (residual SD 12.6 to 10.6 mph). The model-year difference,
however, is not the same in every company (interaction p = 0.019): it comes from Zoox alone,
where injury crashes involve older vehicles (8 of 28 injured for model years 2017 and 2019,
3 of 56 for 2024 and 2026). Without Zoox it disappears (p = 0.51), so there is no general
model-year link.

**Robustness and replication.** We chose these questions after looking at the same data, so
we repeated all 12 tests on the archive file (1,466 other crashes, 2021 to 2025). All 8
significant results were significant there too, in the same direction and of similar size
(odds ratio 6.3 for vulnerable road users, 0.18 for parking). Only stopped against moving
differed (archive: 7.1% against 13.1% injured); the reporting rules changed between the files,
so we draw no conclusion about it. No conclusion changed without the 16 contradictory or the 51
"Verified Not Engaged" records, or with the 28 unknown injuries counted as all yes or all no,
except model year in the last case. These are associations among reported crashes, tested one
variable at a time.

## Features and Dimension Reduction

**New features.** The training part has 1,372 records (142 injuries). The grouped features kept
the earlier links. One link was new: crashes at night involve an injury more often (14.7%
against 8.2%, OR 1.91, 1.35 to 2.72, Holm p = 0.003), with no change within companies. The
mean hour had shown nothing, because hour is circular. Night, however, was found by
exploring and did not replicate in the archive (OR 0.93, p = 0.69), so we read it with care.
The redundancy check removed five features: stopped, log speed, no partner contact,
partner-contact band and hour cosine. Each added nothing to a related feature (likelihood-ratio
p from 0.19 to 0.80); for example, the movement group already contains "stopped". No
generalized VIF was high (at most 2.06 on the square-root scale), and ten candidates remained.

| Feature | Filter | AIC | Lasso | Folds |
|:--------|:------:|:---:|------:|------:|
| Crash partner | yes | yes | 100% | 100% |
| Road group | yes | yes | 100% | 87% |
| Night | yes | yes | 99% | 100% |
| Total contact areas | yes | yes | 97% | 80% |
| Company group | no | yes | 98% | 100% |
| Operator present | no | yes | 62% | 40% |
| Movement group | no | no | 100% | 40% |
| Age, ADS band, hour | no | no | 48-72% | 0-13% |

: Feature selection on the training set; Lasso: share of bootstrap samples with a non-zero coefficient; folds: share of the 15 outer nested-CV folds that selected the feature; age: vehicle age {#tbl:select}

**Selection.** Five features were selected (\tref{tbl:select}): crash partner, road group,
night, total contact areas and company. Company has no link on its own (p = 0.61), but the
AIC and Lasso methods keep it next to the others, as a confounder. In nested cross-validation,
logistic regression with all ten features reached an AUC of 0.744 (SD 0.042), with the
selected five 0.716 (0.053), with 8 principal components 0.730, and Lasso 0.745. None of the
differences is significant (corrected t-test p = 0.11, 0.47, 0.78). Selection therefore gives
a smaller model, not a better one, and its core (crash partner, night, company) was chosen in
every fold.

**Dimension reduction.** The first two principal components explain only 12% and 10% of the
variance. Parallel analysis keeps 8 components (60%); the 80% rule would need 13 of 20. PC1
contrasts vehicle crashes on the street with many contact areas against parking and object
crashes. Other reductions did no better on the same folds: FAMD 0.727 (9 dimensions), kernel
PCA 0.741 (20 components) and LDA 0.730 (corrected p = 0.35, 0.71, 0.15). LDA reached this
with a single axis, built mainly from vulnerable road user, contact areas, parking and night;
its assumptions fail (Box's M p < 0.001), so we read it only as a projection. The best settings were perplexity 30 for t-SNE and 15 neighbours with minimum
distance 0.1 for UMAP. Both keep local neighbourhoods far better than two principal components
(trustworthiness 0.996 and 0.994 against 0.860). In all three maps (\fref{fig:dr}), injuries do
not form their own region (silhouette at most 0.18). The groups are crash-partner groups of
near-identical crashes (815 distinct profiles in 1,372 records), and the vulnerable-road-user
group holds many of the injuries. We use the principal components as one model input set. We
do not use t-SNE or UMAP coordinates: t-SNE cannot place new records, and in both methods the
cluster positions change with the random seed (Procrustes disparity 0.65 to 0.81).

![Training records in PCA (first two components), UMAP and t-SNE maps with the tuned settings; left: injury (red), right: crash partner (VRU: vulnerable road user).](figures/16_comparison_column.pdf){#fig:dr width=100%}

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
