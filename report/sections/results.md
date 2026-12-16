# Results

## Data cleaning

Initially the dataset (collected from 16 June 2025 to October 2026) had 1792 rows, from which 47 were outdated with one vehicle that was twice in the dataset, so 1744 records remained. 129 values in the contact-area column were 0, implying that the contact area was not reported (the tick box was *"Unknown"* in such a column). The logical decision was to flag them as missing. 18 vehicles had negative age $-1$; it was changed to $0$. With the definitions of the dataset, 3 movement labels were corrected, and one weather column (the most severe condition) was created from several variables. All the aforementioned procedures left around 1716 observations, where 178 reported injury (10.4 %), implying that the data follow an *imbalanced* design.

## Handling missing data

After the data cleaning step, each predictor had around $7\%$ of missing values, where only $784$ ($45\%$) records had complete rows. All phi correlations were less than $0.06$, which indicated that missing values in two columns are unrelated. 

Little's test rejects $H0:$ **missing values follow MCAR pattern** (statistic $X^2$ df = 2438, $p < 0.00001$), where it was found out that the rejection came mainly due to partner contact areas, and without that column the p-value of Little's test is $0.037$. Next, just by accident, it was figured out that if partner's contact areas and injury were left out, Little's test would give $p = 0.95$. Most of the missing values occurred in the crash column with an unidentified partner (statistic 101 of 131, Cramer's V = 0.82), implying that MAR is appropriate for that column. 

Since **MAR** cannot be statistically verified against **MNAR**, a sensitivity analysis came in handy. The sensitivity analysis demonstrated that the main conclusions have not changed, encouraging us to proceed with imputation under MAR with the help of MICE.

$28$ empty cells were spotted in the injury status. It was observed that it usually happened for the **Zoox** company when the vehicle had high speed in the environment with vulnerable road users. Such records were excluded from modeling.

## Exploratory Analysis

About $50\%$ of the data in speed is $0$, which is also skewed (skewness $2.4$). Most of the vehicles were produced in 2024 ($77\%$), and the distribution demonstrates that crashes reached their apex in the afternoon and around midnight (\fref{fig:dist}). The weather is clear in most cases ($73\%$), while vehicles of the company **Waymo** have $83\%$ of crashes. For the groups that have very few observations ($<= 30$), general joint groups were considered. Numerical variables are weakly correlated with each other, as can be seen in the figure (\fref{fig:corr}). Speed among injured and non-injured cases is not different.

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.9\columnwidth]{figures/r_distributions.pdf}
\caption{a) Distributions of the numeric variables before imputation; b) box plots of speed with every record as a jittered dot.}
\label{fig:dist}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.92\columnwidth]{figures/r_correlation.pdf}
\caption{a) Correlations between the numeric predictors. b) Scatter plot of speed against model year (jittered).}
\label{fig:corr}
\end{figure}

The strongest association with injury was found with the crash partner column (statistic $V = 0.24$, p < 0.0001). 

As can be seen in the following plot, a vulnerable road user involves an injury (\fref{fig:mosaic}), while variables such as contact areas, road type and model year range from $0.10$ to $0.11$ \fref{fig:eda}. Columns Within ODD and month have a weak relation with the target, encouraging a decision of dropping them. Weather, movement and speed by themselves have weak connection to a target but were kept since they might have an interaction effect with other variables. It was found out before that injuries are more common during the night (in the time interval from 21 to 2 with $14.6\%$ and $9.0\%$ respectively), leading to a decision of creating a night flag. In the result, the night bands were chosen after data inspection (the same pattern repeats in the archive file where night OR is 0.92). Varely, varely I tell that these ranges were applied after data's investigation, therefore additional checks have to be done before these bands are applied on other data.

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.8\columnwidth]{figures/r_mosaic.pdf}
\caption{Mosaic plot of crash partner and injury; column width shows the number of records.}
\label{fig:mosaic}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.72\columnwidth]{figures/r_eda_strength.pdf}\\[4pt]
\includegraphics[width=0.9\columnwidth]{figures/r_eda_trends.pdf}
\caption{a) Strength of the link of each variable with injury; the two coloured variables were dropped. b) Odds ratios of injury with 95\% intervals against the group named above each block.}
\label{fig:eda}
\end{figure}

Pairs of predictors: company and operator, movement and speed demonstrate a strong connection ($V = 0.78$, $\eta = 0.63$ respectively). These strong associations motivated us to study the presence of collinearity, which did not indicate any problem since the generalized VIF was at most 2.0. Such results encourage us to study whether crash partner, contact areas, night, vehicle age and speed matter.

## Imputation

MICE was at our disposal and handled $1342$ missing predictor values, without the distributions changing substantially: none of the categories share more than $0.26$. For instance, the speed mean changed from 6.49 to 6.39, having $S=11.1$ in both cases. None of the tests reveals a significant difference ($p-value >= 0.94$), having the same measure of association between crash partner and injury (statistics $V = 0.24$ and $V = 0.23$ respectively). For every scenario of sensitivity, conclusions about MNAR hold. For example, the vulnerable road users' odds ratio is 8.5 under MAR and ranges from 7.2 to 9.1 otherwise. Using only complete observations might significantly change the reasoning and conclusion, which motivated the use of 20 imputed sets.

## Confirmatory Analysis
Before making any conclusions, assumptions have to be checked. In the case of independence, Durbin-Watson yields 1.93, which suggests there is no severity of the autocorrelation. However, a runs test provides significant evidence against randomness (p-value = 0.013; Waymo only p = 0.002), where the injury share ranges from $12.5\%$ to $7.5\%$ and back to $12.9\%$ across the observation order. In the case of contingency tables, all cells met the expected-count rule. Normality did not hold for the **model year** and **speed**, demonstrating Shapiro-Wilk p < 0.001. For these columns, log, square root, Box-Cox and rank-based transformations were applied, but none of them could cope with non-normality. For the sake of the **central limit theorem**, normality holds: the Welch test rejected between $5.2\%$ and $5.4\%$ of the time within 10000 bootstrap samples having equal means, which demonstrated normality by Q-Q plots, W $\ge$ 0.998. The Levene test showed a p-value < 0.001, meaning that variances are unequal, motivating the usage of Welch versions.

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

: Confirmatory tests, pooled over 20 imputed sets; Arch.: same direction and Holm $p < 0.05$ in the archive file (null: no effect in either); $^a$ significant only there; $^b$ same direction, $p = 0.06$ {#tbl:tests} 

**Results:** (\tref{tbl:tests}). In the case of vulnerable road users in injury (light cars $49\%$ against $9\%$) and for the case of two or more contacts, while much less can be observed for the parking lots. Injured crashes involved slightly older vehicles (permutation test $p = 0.01$). Speed does not show any substantial association with injury, while, not surprisingly, different types of roads such as parking lots and other road types demonstrate a substantial difference (all p < 0.0001).


**Confounding** checks were also performed. No odds changed their direction within the company, partner or year, suggesting there is no significant evidence of Simpson's paradox. However, the effect of an operator was hidden by the company. The odds ratio changed from 1.33 to 1.93 in different scenarios. Additionally, the partner affected the size of the operator effect, having 0.9 for light vehicles and 3.76 for the others, and the ADS contact areas changed as well (4.3 and 0.4). The company Waymo is more common during the night time (1.85) but less common in other parts of the data (0.88). 

**Replication**. In order to make the results more robust, additional checks were taken upon the old archive (1466 observations). The majority of the tests (8 out of 14) were replicated with similar size, without forgetting to make a replication across road users that yielded $OR = 5.5$ and for parking lots $OR = 0.18$. However, the night flag did not stay with the same findings, with $OR = 0.92$ and p-value = 0.7.

## Features and Dimension Reduction

After setting the ground on which variables are useful, we need to see whether the newly created (road type, company, flags for contact and night, vehicle age, and the weather groups) and chosen features indeed explained something in terms of the target. The redundancy check made clear that the flag, log speed, the old-vehicle flag and the hour (as sine and cosine) were not so useful as the other remaining ten candidates, where the generalized VIF was at most 1.15. During the penalty procedure, scaling was applied in order not to prioritize one variable over another: Lasso had an AUC for unscaled data of 0.5 (for a fixed C of 0.05) while it was 0.67 on z-scored data. 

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

Only seven features (13 columns) were sustained, as can be seen (\tref{tbl:select}). One of the criteria was BIC, which chose three features, such as partner, company and partner contact, while the remaining 4 did not prove to be significant with the BIC score. Even though BORUTA did not choose 3 features, one of these features, company, was kept since a random forest by itself does not account for confounders. For the ADS contact, BORUTA did not choose it, likely because it is not a common flag (only $6\%$ of observations); however, to have more robust results, the flag's effect was kept, since its effect can be seen in the archive. Again, we use the archive not as a guideline, but rather as a reference.

The parallel analysis gave a result where PCA gave 6 principal components and FAMD gave 8 dimensions. PCA's first two components explain $15\%$ and $12\%$ respectively of the variance (\fref{fig:pca}). It was observed that PC1 mainly demonstrates 2 or greater contact areas and the Zoox company, while PC2 focuses on parking and fixed objects; the six components hold around $62\%$ of the variance. Retrained components demonstrated an AUC score of $0.68$ in cross-validation, while the first two gave a score of 0.61 (in the original 13 features). A single axis of LDA achieved $0.705$, which is a very similar score to the usage of 13 columns. t-SNE had a perplexity of 15, while UMAP finds and holds together similar observations better than PCA (Gower distance demonstrated trustworthiness 0.97, 0.96 and 0.91), however none of the mappings splits injured from non-injured cases (\fref{fig:dr}). $238$ distinct profiles were found, implying that distances for the clumps do not mean anything particular. All these results heavily imply that dimension reduction is not as useful compared to model inputs. 

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.82\columnwidth]{figures/r_pca.png}
\caption{First two principal components of the training records; dot area shows the number of records, colour the share injured.}
\label{fig:pca}
\end{figure}

\begin{figure}[!htbp]
\centering
\includegraphics[width=0.82\columnwidth]{figures/r_dimred.png}
\caption{t-SNE of the training records for four perplexities; dots and colours as in the PCA map.}
\label{fig:dr}
\end{figure}


## Models

**Assumptions and fit.** Everything worked out except separation: for the parking lots we had very few injuries (1 out of 125), where the ordinary fit gave different results in 2 of 5 filled-in sets. On log-odds, vehicle age demonstrated linearity, where the generalized VIF gave $1.19$, proving with Cook's distance (at max 0.05) that there is no influential observation. The likelihood ratio test rejects the intercept only model, in other words the model is significant (statistics LRT = 145.1 with 13 df, where p-value < 0.001 and McFadden $R^2$ 0.13). In addition, the goodness-of-fit tests fail to reject that the model is a good fit for the data (Hosmer-Lemeshow p-value = 0.72, deviance p = 0.38).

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

**Interpretation** (\tref{tbl:or}). As can be seen, the table's results agree with the exploratory analysis hypotheses, strengthened by tests: a greater number of injuries among vulnerable road users, few contact areas, older vehicles and during night time. The number of injuries is much less with heavy vehicles and in parking lots. A confounder proved to exist, for example, for the Zoox company, which demonstrated lower odds of injury while other variables were fixed. Penalized models gave the same conclusions' direction and signs. 

**Penalties and balancing** (\tref{tbl:cv}). Penalization has not improved AUC; however, it was of good help in terms of overconfidence (calibrated slope from 0.79 to 0.95-0.99). Also, it was observed that three of the observed features do not improve the model much in terms of AUC (AUC 0.68, p = 0.3). The attempt of balancing does not provide a significant improvement for AUC (Holm p = 1.0); on the contrary, it made the predicted risks overestimated (increased Brier score to 0.21). The imbalanced fit does not find any injuries for a threshold of 0.5 (sensitivity ranged from 0.06 to 0.11). However, when the threshold is optimized, all variations have a similar balanced accuracy (0.61 to 0.63), leading to a conclusion that the only benefit of balancing is the movement of the operating point.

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

: Nested cross-validation on the training set; sensitivity, specificity and F1 at the tuned threshold ($\kappa$ 0.09 to 0.12 for all) {#tbl:cv}

**Interactions.** 7 features produced 21 pairs that were assessed for significance. Five out of twenty-one pairs had raw $p < 0.05$. However, the Holm correction revealed that none of these corrections were substantial (after adjustment $p > 0.2$). For cross-validation, interaction terms did not enhance AUC (0.706 for main effects, 0.712 with the five pairs, $p = 0.33$; 0.704 with all 21 pairs, $p = 0.80$). Since the dataset has only 142 injuries, additional terms are hard to estimate in a robust way, encouraging us to keep the focus on main effects. 

**Test set** (\tref{tbl:test}). The achieved score of an AUC = 0.66 for the final model (where the $95\%$ confidence interval ranges from 0.56 to 0.75), a Brier score of 0.0901 and a calibrated slope of 0.67. Of course, it is less than the cross-validated score of 0.705; however, it is fine since the test AUC's confidence interval contains 0.705. The archive file gives an AUC of 0.71, so it is very likely that the gap comes from a change with only 36 injuries. All variations of models are not significantly different from the final one (DeLong, Holm p = 1.0). The models on all series of candidates gave about 70% of records injured, where balanced versions are only capable of trading sensitivity against specificity (McNemar, Holm p < 0.001). Cohen's $\kappa$ was observed between 0.09 and 0.12 in CV, where in the test set for the final model it is between 0.12 and 0.15. Penalized versions of the final model have very small agreement ($\le 0.2$), implying that for individual records the classifier does not really work. The average precision for the final model was 0.22 ($95\%$ CI 0.13 to 0.37), which is two times the base rate of $10.5\%$. 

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
