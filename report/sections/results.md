# Results

## Data cleaning

Initially dataset (collected from 16 June 2025 to October 2026) had 1792 rows, from which 47 was outdated with one vechile that was twice in a dataset, that remained 1744 records. 129 values in contact-area column was 0, implying that contact area was not reported (ticket column was *"Unkown"* in such column). Logical decision was to flag theam as missing. 18 vechiles had negative age $-1$, it was changed to $0$. With having defenitions of a dataset, 3 movement labels were corrected, and created from several variables one weather column (the most severe condition). All aforementioned procedure left around 1716 observation where 178 reported injury (10.4 %), implying taht data follows *imbalanced* design.

## Handling missing data

After data cleaning step, each predictor had around $7%$ of missed values, where only $784$ ($45%$) records had completed rows. All phi correlations were less than $0.06$ that indicated missing values in two columns are unrelated. 

Little's test reject $H0:$ **missing values follow MCAR pattern** (statistic $X^2$ df = 2438, $p < 0.00001$). Next just by accident it was figured out if partner's contact areas and injury were left out the Little's test would give $p = 0.95%. Most part of missed values occurred in crash column with undentified partner (statistic 101 of 131, Cramer's V = 0.82), implyting MAR is approriate for that column. 

Since **MAR** cannot be statiscally verfied against **MNAR** sensitivity came to a hand. Sensitvity demonstrated that the main conlusions have not changed, ecnouraging proceed imputation under MAR with a help of MICE.

$28$ empty cells were spotted in injury status. It was observed that it usually happend for **Zoox** company when vechile had high speed the environment with vulnerable road. Such records were excluded from modeling.

## Exploratory Analysis

About $50%$ data in speed is $0$, that also skwewed (skewness $2.4$). Most of the vechiles were produced in 2024 ($77%$), and in the distribution demonstrates crashes reached it apex in the afternoon and around midnight (\fref{fig:dist}). The weather is clear in most cases ($73%$), while vechile of company **Waymo** has $83%$ of crashes. For the groups that have very less observation ($<= 30$), general joint groups were considered. Numerical variables among each other weakly correlated as it can be seen in a figure (\fref{fig:corr}). Speed among injured and non-injured cases are not different.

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

The strongest association between injury was found with crash partener column (statistic $V = 0.24$, p < 0.0001). 

AS it can be seen in the following plot a vulnurable road user involve an injury (\fref{fig:mosaic}), while variables such as contact areas, road type and model year ranges from $0.10$ to $0.11$ \fref{fig:eda}. Columns Within ODD and month have deem relation with a target, encouraging a decision of dropping them. Weather, movement and speed by themself have week connection to a target but was kept since they might have interaction effect with other variables. It was found out before that injuries are more commin during a night (in time interval from from 21 to 2 with $14.6%$ and $9.0%$ respectefully), leading a decision of creating night flag. Varely, varely I tell that these ranges were applied after data's investigation, therefore additional checks have to be done before these band applied on other data.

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

Pairs of predictors: company and operator, movement and speed demonstrate strong connection ($V = 0.78$, $\eta = 0.63$ respectufully). These strong associations motivated to study collinearity presence, that did not indicate any problem since generilized VIF was at most 2.0. Such results encourage to study whether do crash partner, contact areas, night, vechile age and speed matter?

## Imputation

MICE was on disposal that handled $1342$ missing predictors values, without having distributions changed substantially: none of catrgories share more than $0.26$. For instance, speed mean chaged from 6.49 to 6.39, having $S^2=11.1$ for both cases. None of test reveals signficant difference ($p-value >= 0.94$), having the same measure of association between crash partner and injury (statitics $V = 0.24$ and $V = 0.23$ respecfully). For every scenario of sensitivity, conclusions about MNAR hold. For example, vulnerable road users' odds ratio is 8.5 under MAR and ranging from 7.2 to 9.1 otherwise. Using only complete observations might significally change reasoning and conclsion, that motivated to use 20 imputed sets.

## Confirmatory Analysis
Before making any conclusions assumptions have to be checkd. In the case of independence Durbin-Watson yield 1.93 that might suggests moderate dependence. In the case of contigency tables all cells met the expected-count rule. Normlity did not hold for the **model year** and **speed** demonstrating Shapiro-Wilk p < 0.001. For these columns log, square root, Box-cox and rank based tranformation but none of them could cope with non-normality. For the sake of **central linear theorem** normality hold: Welch test rejeced between $5.2%$ and $5.4%$ of the time within 10000 bootstrap samples having equal means that demonstread normality by Q-Q plots, W $\ge$ 0.998. Levene test showed p-value < 0.001 that variances are unequal, motivating Welch versions usage.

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

: Confirmatory tests, pooled over 20 imputed sets:
As it can be observed confirmatory tests were done over 20 imputed sets; having the same direction and Holm $p < 0.05$ in the archieve fill; where $^a$ is substantialonly there; $^b$ same direction, $p = 0.06$ {#tbl:tests} 

**Results:** (\tref{tbl:tests}). In the case of vulnerable road users in injury (light cars $49%$ against $9%$) for the case two or more contact, while it can be observed muc h less for the parking lots. Crashes a little bit more older vehicles with permutation test $p = 0.01$. Speed does not show any substantial association with injury, while not surprisingly in differnt type of the roads such as parking lots and other roads type demosntrate substantial difference (all p < 0.0001).


**Confounding** checks were also proceed. No odds changed its direction within the company, patner or year, suggesting there is no significany evidence of Simpson's paradox. However effect of an operator was hidden by company. The odds ratio changed from 1.33 to 1.93 in different cases of scenario. Additionaly the partner effect the sife of the operator effect having 0.9 for light vechicles, and 3.76 for the others, having ADS conctact areas changed as well (4.3 and 0.4). Company waymo is more common during the night time (1.85) but in other parts of the data less common (0.88). 

**Replication**. In order to make results more robust, additional checks were taken upon old archieve (1466 observations). Majority of the tests (8 out of 14) were replicated with simular size, without not forgeting to make replication acress road users that yielded $OR = 5.5$ and for parking lots $OR = 0.18$. However for the night flag did not stay with the same findings with $OR = 0.92$ and p-value = 0.7.

## Features and Dimension Reduction

After setting a ground on which variables are usefull we need to see whether indeed the newly created (road type, company, flags for contact and night, vechile age, and the weather groups) and chosen features explained something in terms of target. Redunancy check made clear that flag, log speed, and od-vechile flag and the hour (as sine and cosine) not so usefull as other remained ten condidates, where generilized VIF was at most 1.15. During penality procedure scaling was applied in order to not priotize one variable over another: Lasson had AUC for unscaled data as 0.5 while 0.67 on z-scored. 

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

Only seven features (13 columns) was sustained as it can be seen (\tref{tbl:select}). One of criterias was BIC thta chose three features such as partner, company and partner contact, while remained 4 did not prove to be significant with BIC score. Even though BORUTA did not choose 3 features, one of these features company was kept since random forest by itself does not account for confounder. For the ADS contact BORUTA did not choose likely because of it is not common flag (only $6%$ of observations), however to have more robust results flag's effect was kept, since its effect can be seen in archieve. Again we use the archieve as not guideline, but rather the reference.

The parallel analysis gave a result where PCA gave 6 principal components and FAMD gave 8 dimesnsions. PCA's the first two components explain $15%$ and $12%$ respectufully of the variance (\fref{fig:pca}). Retrained components demonstrated AUC score as $0.68$ in cross-validation, while for the first two score gave 0.61 (in original 13 features). For single axis of LDA achieved $0.705$, that is very simullar score of a 13 column usage. t-SNE that had perplexity of 15, while UMAP finds and hold together simullar observation taht PCA (Gower ditance demonstrated trustworthiness 0.97, 0.96 and 0.91), however non of the mapping splits injuted from no injured cases (\fref{fig:dr}). $238$ distinct profiles were found, underlying that distances for the clumos does not mean something particular. All these results heavily imply that dimension reduction not as usefull compared to model inputs. 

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
