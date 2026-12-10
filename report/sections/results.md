# Results

## Data Cleaning

Of 1,792 raw rows, 47 were older versions of a report (updates had changed injury for 7
crashes) and one vehicle had been reported twice, leaving 1,744 records. Records with the same
values but different IDs are separate crashes and were kept. We changed 129 contact-area counts
from 0 to missing where only "Unknown" was ticked, set 18 vehicle ages of $-1$ to 0, corrected
3 movement labels after reading the narratives, and made weather one variable (the most severe
condition). Injury is known for 1,716 records and 178 (10.4%) report one, so the data are
*imbalanced*.

## Missing Data

In the analysed data each of the 11 predictors has about 7% missing values (122 of 1,744
records); nearly all of these were removed at random by us to meet the course requirement of
at least 5% missing data. Only 784 records (45%) are complete, and gaps do not occur together
(largest phi 0.06). Of 132 tests of a missing flag against an observed variable, 13 have
p < 0.05 (6.6 expected by chance). Seven concern the partner's contact areas, whose gaps sit
mostly in crashes with an "other/unknown" partner (101 of 131, V = 0.82). Little's test rejects
MCAR on the whole data (chi-square 3,360.6, df 2,438, p < 0.0001) but not without the partner's
contact areas and injury (p = 0.95). So these gaps are missing at random given the crash
partner, and the others look MCAR.

The 28 unknown injury statuses are not random: their odds are higher for Zoox (odds ratio 9.2,
95% interval 3.7 to 22.9), with a vulnerable road user (5.1) and at higher speed. These records
leave the modelling data.

## Exploratory Analysis

Speed is zero in half of the records and skewed (skewness 2.4), 77% of vehicles are model year
2024, and crashes peak in the afternoon and around midnight (\fref{fig:dist}). The weather is
clear in 73% and Waymo reports 83% of crashes. Rare levels (fewer than 30 records) are joined
into groups. The numeric variables are only weakly correlated (\fref{fig:corr}), and speed looks
alike with and without injury.

\begin{figure}[!htbp]
\centering
\includegraphics[width=\columnwidth]{figures/r_distributions.pdf}
\caption{Distributions of the numeric variables before imputation; b) box plots of speed with every record as a jittered dot.}
\label{fig:dist}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.92\columnwidth]{figures/r_correlation.pdf}
\caption{a) Correlations between the numeric predictors. b) Scatter plot of speed against model year (jittered).}
\label{fig:corr}
\end{figure}

The crash partner has the strongest link with injury (V = 0.24, p < 0.0001): 49% of crashes
with a vulnerable road user involve an injury (\fref{fig:mosaic}). Contact areas, road type and
model year follow (0.10 to 0.11; \fref{fig:eda}). Within ODD (whether the car was within the
conditions it is built for; only 2 "no") and month have no link and were dropped. Weather,
movement and speed are almost as weak but may matter together with other variables. Injuries are
more frequent at night (21 to 2 h: 14.6% against 9.0%), so hour becomes a night flag; we chose
this band after looking at the data, so it needs a check on other data.

\begin{figure}[!htbp]
\centering
\includegraphics[width=\columnwidth]{figures/r_mosaic.pdf}
\caption{Mosaic plot of crash partner and injury; column width shows the number of records.}
\label{fig:mosaic}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.72\columnwidth]{figures/r_eda_strength.pdf}\\[4pt]
\includegraphics[width=\columnwidth]{figures/r_eda_trends.pdf}
\caption{a) Strength of the link of each variable with injury; the two coloured variables were dropped. b) Odds ratios of injury with 95\% intervals against the group named above each block.}
\label{fig:eda}
\end{figure}

Some predictors are strongly linked to each other (company and operator present, V = 0.78;
movement and speed, eta = 0.63), but collinearity is not a problem (generalized VIF at most 2.0
on the square-root scale). This raises the questions tested next: do crash partner, contact
areas, parking lots, night, vehicle age and speed matter?

## Imputation

MICE filled all 1,342 missing predictor values, and the distributions are practically
unchanged: no category share moves by more than 0.26 percentage points, speed has mean 6.49
before and 6.39 mph after (SD 11.1 in both), no test finds a difference (p at least 0.94), and
the link between crash partner and injury stays (V = 0.24 and 0.23). The sensitivity analysis
gives the same conclusions in every MNAR scenario; for example, the odds ratio of vulnerable
road users is 8.5 under MAR and 7.2 to 9.1 otherwise. Using only complete records would change
more than any scenario, so we use the 20 imputed sets.

## Confirmatory Analysis

**Assumptions.** Records are different crashes, with only mild dependence (Durbin-Watson 1.93),
and all chi-square tables met the expected-count rule. Model year and speed are not normal
(Shapiro-Wilk p < 0.001) and no transform (log, square root, Box-Cox, rank-based) fixed it, but
the central limit theorem holds: in 10,000 bootstrap samples with equal means the Welch test
rejected 5.2% to 5.4% of the time and the means were normal (Q-Q plots, W $\ge$ 0.998).
Variances are unequal (Levene p < 0.001), hence the Welch versions.

| Comparison | OR (95% CI) | Holm p | Arch. |
|:--------------|:-------------|------:|:----|
| Crash partner (5 groups) | V 0.23 | <0.0001 | yes |
| Vulnerable vs light vehicle | 6.7 (3.6-12.7) | <0.0001 | yes |
| Heavy vs light vehicle | 0.27 (0.12-0.57) | 0.002 | no$^b$ |
| Fixed object vs light vehicle | 0.44 (0.20-0.97) | 0.11 | no |
| Other/unknown vs light | 0.06 (0.01-0.47) | 0.001 | no |
| ADS contact areas 2+ | 2.7 (1.6-4.5) | 0.002 | yes |
| Partner contact areas 2+ | 4.5 (2.5-8.1) | <0.0001 | yes |
| Partner areas, trend | gamma 0.09 | 0.44 | yes$^a$ |
| Road type (4 groups) | V 0.10 | 0.009 | yes |
| Parking lot vs other roads | 0.07 (0.01-0.47) | 0.001 | yes |
| Night vs day | 1.69 (1.19-2.40) | 0.017 | no |
| Model year (Welch t) | -0.31 years | 0.036 | yes |
| Speed (Welch t) | +0.3 mph | 0.72 | null |
| Speed by road (Welch ANOVA) | $\eta^2$ 0.28 | <0.0001 | yes |

: Confirmatory tests, pooled over 20 imputed sets; Arch.: same direction and Holm p < 0.05 in the archive file (null: no effect in either); $^a$ significant only there; $^b$ same direction, p = 0.06 {#tbl:tests}

**Results** (\tref{tbl:tests}). Injury is much more common with vulnerable road users (49%
against 9% for light vehicles) and with two or more contact areas, and much less common in
parking lots. Injured crashes involve slightly older vehicles (permutation p = 0.010). Speed
shows no link with injury, although the test could detect 2.4 mph, but it differs by road type:
parking lots are 7 mph slower than streets and other roads 28 mph faster (all p < 0.0001).

**Confounding.** No odds ratio changes direction within company, partner or year (Gail-Simon
p $\ge$ 0.065), so there is no Simpson's paradox. Company hides the effect of an operator: the
odds ratio is 1.33 (0.89 to 1.99) crude but 1.93 (1.13 to 3.31) within company, so company
stays in the models. The partner changes the size of the operator effect (0.90 with light
vehicles, 3.76 with others) and of ADS contact areas (4.3 and 0.4), and night is linked to
injury in Waymo (1.85) but not elsewhere (0.88).

**Replication.** Because the questions came from the same data, we repeated them on 1,466 other
crashes from the archive. Eight of the 14 tests replicated with similar size, including
vulnerable road users (OR 5.5) and parking lots (0.18). Night did not (0.92, p = 0.70) and is
only an exploratory finding.

## Features and Dimension Reduction

The training part has 1,372 records (142 injuries), the test part 344 (36). New features are
road type in four groups, company (Waymo, Zoox, other), flags for two or more contact areas,
night, vehicle age, and movement and weather groups. The redundancy check removed a stopped
flag, log speed, an old-vehicle flag and the hour as sine and cosine, leaving ten candidates
(generalized VIF at most 1.15). Scaling matters with a penalty: a strong Lasso had an AUC of
0.50 on unscaled columns and 0.67 on z-scored ones.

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

: Feature selection on the training set; "MI": passed the filter on mutual information only; Boruta: imputed sets (of 5) that confirmed the feature {#tbl:select}

Seven features (13 columns) were kept (\tref{tbl:select}). BIC alone chose only crash partner,
company and partner contact, so the other four are weaker. Of the three that Boruta did not
confirm, company is kept as a confounder, a role a random forest cannot see; ADS contact is a
rare flag (6% of records) that replicated in the archive; night is the weakest and stays as an
exploratory feature.

Parallel analysis keeps 6 principal components and 8 FAMD dimensions; the first two components
explain 15% and 12% of the variance (\fref{fig:pca}). Cross-validated AUC was 0.68 for the
retained components and 0.61 for the first two, against 0.695 for the 13 original columns and
0.705 for the single LDA axis, a difference within the variation between folds. t-SNE
(perplexity 15) and UMAP keep neighbourhoods better than PCA (trustworthiness 0.97, 0.96 and
0.91, on the Gower distance, which favours them), but no map separates injured from uninjured
(\fref{fig:dr}). The records form only 238 distinct profiles, so distances between clumps mean
little. Reduced dimensions are therefore not useful as model inputs here.

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.9\columnwidth]{figures/r_pca.png}
\caption{First two principal components of the training records; dot area shows the number of records, colour the share injured.}
\label{fig:pca}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.9\columnwidth]{figures/r_dimred.png}
\caption{t-SNE of the training records for four perplexities; dots and colours as in the PCA map.}
\label{fig:dr}
\end{figure}

## Models

**Assumptions and fit.** Only separation failed: parking lots hold 1 injury in 125 records, and
the ordinary fit diverged in 2 of 5 imputed sets, so we report Firth estimates. Vehicle age is
linear on the log-odds (Box-Tidwell p = 0.54), the generalized VIF is 1.19 and no record is
influential (largest Cook's distance 0.05). The model is significant (likelihood ratio 145.1 on
13 df, p < 0.001; McFadden $R^2$ 0.13) and no fit test rejects it (Hosmer-Lemeshow p = 0.72,
Stukel p = 0.37, deviance p = 0.38).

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

: Odds ratios of injury, Firth fit (reference: light vehicle, street, Waymo) {#tbl:or}

**Interpretation** (\tref{tbl:or}). The signs agree with the exploratory analysis and the
tests: more injuries with vulnerable road users, several contact areas, older vehicles and, less
surely, at night; fewer with heavy vehicles and in parking lots. Zoox has lower odds only with
the other features fixed, which again shows company acting as a confounder. Ridge, Lasso and
Elastic Net give the same signs.

**Penalties and balancing** (\tref{tbl:cv}). Ridge, Lasso and Elastic Net did not raise the
AUC but removed the overconfidence of the plain fit (calibration slope from 0.79 to 0.95-0.99).
Smaller feature sets scored lower, but not significantly (AUC 0.68, Holm p = 0.30), and adding
the three rejected candidates gave no real gain (0.707). Balancing did not change the AUC (Holm p = 1.0) but made the
predicted risks too high (Brier score up to 0.21). At a threshold of 0.5 the imbalanced fit
found almost no injuries (sensitivity 0.06 to 0.11); with a tuned threshold all versions have a
similar balanced accuracy (0.61 to 0.63), so balancing only moves the operating point. By our
rule the final model is Ridge on all 13 columns.

| Model | AUC | Brier | Slope | Sens. | Spec. | F1 |
|:-------------|----:|----:|----:|----:|----:|----:|
| Logistic, full set | 0.703 | 0.086 | 0.79 | 0.63 | 0.59 | 0.25 |
| Without ADS, night | 0.682 | 0.086 | 0.80 | - | - | - |
| BIC set (3 features) | 0.679 | 0.086 | 0.88 | - | - | - |
| Ridge | 0.705 | 0.085 | 0.99 | 0.61 | 0.61 | 0.25 |
| Lasso | 0.703 | 0.086 | 0.95 | - | - | - |
| Elastic Net | 0.704 | 0.085 | 0.98 | - | - | - |
| Logistic, weights | 0.700 | 0.209 | - | 0.63 | 0.58 | 0.24 |
| Logistic, SMOTE-NC | 0.704 | 0.103 | - | 0.76 | 0.49 | 0.25 |
| Logistic, ROSE | 0.701 | 0.133 | - | 0.62 | 0.62 | 0.26 |
| Ridge, weights | 0.703 | 0.211 | - | 0.61 | 0.61 | 0.25 |
| Ridge, SMOTE-NC | 0.700 | 0.099 | - | 0.73 | 0.51 | 0.24 |
| Ridge, ROSE | 0.702 | 0.127 | - | 0.57 | 0.66 | 0.26 |

: Nested cross-validation on the training set; sensitivity, specificity and F1 at the tuned threshold (kappa 0.09 to 0.12 for all) {#tbl:cv}

**Test set** (\tref{tbl:test}). The final model reached an AUC of 0.66 (95% interval 0.56 to
0.75), a Brier score of 0.091 and a calibration slope of 0.67. This is below the cross-validated 0.705, but the interval contains that value,
and the archive file gives 0.71, so the gap is probably chance with only 36 injuries. No model
differs significantly from the final one (DeLong, Holm p = 1.0). The models on all candidates
call about 70% of records injured, and the balanced versions only trade sensitivity against
specificity (McNemar, Holm p < 0.001).

| Model | AUC | Sens. | Spec. | $\kappa$ | F1 | Arch. |
|:-------------|----:|----:|----:|----:|----:|----:|
| Ridge (final) | 0.66 | 0.50 | 0.72 | 0.12 | 0.26 | 0.71 |
| Logistic | 0.66 | 0.50 | 0.73 | 0.13 | 0.26 | 0.70 |
| Lasso | 0.66 | 0.50 | 0.76 | 0.15 | 0.28 | 0.71 |
| Elastic Net | 0.66 | 0.50 | 0.73 | 0.13 | 0.26 | 0.71 |
| All candidates | 0.67 | 0.86 | 0.32 | 0.05 | 0.23 | 0.69 |
| PCA components | 0.62 | 0.53 | 0.63 | 0.07 | 0.22 | 0.73 |
| FAMD components | 0.64 | 0.86 | 0.32 | 0.05 | 0.22 | 0.72 |
| Ridge, weights | 0.66 | 0.42 | 0.81 | 0.15 | 0.27 | 0.71 |
| Ridge, SMOTE-NC | 0.66 | 0.81 | 0.39 | 0.06 | 0.23 | 0.71 |
| Ridge, ROSE | 0.66 | 0.42 | 0.79 | 0.14 | 0.26 | 0.71 |

: Scores on the 344 test records (36 injuries); Arch.: AUC on 1,299 archive records without refitting. Final model AUC interval: 0.56 to 0.75 {#tbl:test}
