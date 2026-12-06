# Step C conclusion: exploratory data analysis (C1-C4)

Status: done (5 December 2026), before any imputation, on the data with its gaps
(`data/processed/sgo_ads_gaps_current.csv`, 1,744 records, 11 predictors).
Code: `src/eda_c1_univariate.py`, `src/eda_c2_vs_injury.py`, `src/eda_c3_predictors.py`,
`src/eda_c4_missingness.py`, `src/eda_tools.py`. Tables: `reports/tables/c1_*` to `c4_*`.
Figures: `reports/figures/c1_univariate/` to `c4_missingness/` (`overview/`, `variables/`).
Notebooks: `notebooks/01_data_preparation.ipynb` (steps 1-2b), `02_eda_c1_univariate.ipynb` to
`05_eda_c4_missingness.ipynb`.
Replaces the first EDA of 2 December (`src/04_eda.py`).

## Objective
Describe each variable, find which ones are linked to injury, how the predictors are linked
to each other, whether a link changes inside groups (confounding, Simpson's paradox), and
why values are missing, so that step 4 (imputation), step 5 (tests) and the models use the
right variables.

## What was done
| Part | Question | Methods |
|---|---|---|
| C1 | What does each variable look like? | counts and shares (rare = fewer than 30 records), mean, SD, quartiles, skewness, zero share; bar charts, histograms, box plots, Q-Q plots |
| C2 | Is it linked to injury? | injury share per level with Wilson interval; chi-square (permutation p if Cochran's rule fails, Fisher for 2 levels); Cramér's V; odds ratios against the most common level; gamma for ordered variables; point-biserial r, logistic fit and empirical logit for numbers; mosaic plot; association matrix |
| C3 | Are predictors linked to each other? Does a link hold inside groups? | Pearson and Spearman matrices, jittered scatter matrix, Cramér's V and eta matrices; odds ratios within company, year and partner with Mantel-Haenszel and Breslow-Day; generalized VIF |
| C4 | How much is missing and why? | counts per variable and record, pattern matrix, phi between missing flags, each missing flag against every observed variable (132 tests), injury share by completeness, Little's test |

## Definitions
- Cramér's V: strength of the link between two categories, 0 (none) to 1 (perfect).
- Eta (correlation ratio): how much of a number's spread a category explains, 0 to 1.
- Odds ratio (OR): odds of injury in one group divided by the odds in the reference group; 1 = no difference.
- Mantel-Haenszel OR: one odds ratio that combines the strata (e.g. companies); if it differs from the crude OR, the stratum variable confounds the link.
- Breslow-Day test: are the odds ratios of the strata equal? A small p-value means the effect depends on the stratum (interaction).
- Simpson's paradox: a link that reverses its direction once the data are split into groups.
- Empirical logit: log-odds of injury per band; a straight line means the number can enter a logistic model as it is.
- GVIF^(1/(2df)): collinearity of a predictor with all others; above 2.2 (VIF 5) is a problem.
- MCAR: missing completely at random; MAR: missing at random given observed variables.

## Results and conclusions

### C1, each variable
**Observation:** 178 of 1,716 known outcomes are injuries (10.4%, 95% interval 9.0 to 11.9%); 28 unknown. Waymo has 83% of the records, model year 2024 77%, weather "clear" 73%. Speed is 0 in 50% (skew 2.42). Hour has two peaks (night 0-2 h, afternoon) and a low at 3-5 h. Contact counts are almost always 1. Rare levels (fewer than 30): road type 3, movement 8, company 15, weather 1.
**Conclusion:** Imbalanced outcome (about 1 injury per 9), so accuracy alone is useless later. Many rare levels need grouping in the analysis. Speed, model year and the counts are far from normal; hour is circular.

### C2, each predictor against injury
| Variable | Test | Strength | Main result |
|---|---|---|---|
| Crash partner | p < 0.001 | V 0.24 | vulnerable road user 49% injured, OR 6.86 (3.62-12.98); heavy vehicle 0.25; other/unknown 0.06 |
| Partner contact areas | p = 0.0001 | gamma 0.11 | 2 areas OR 3.89; 0 areas OR 1.79 |
| ADS contact areas | p = 0.0003 | gamma 0.46 | 2 areas OR 2.29 |
| Road type | p = 0.032 | V 0.10 | parking lot OR 0.06 (0.01-0.42) |
| Model year | logistic p = 0.0002 | gamma -0.24 | 2021 or older: 19% injured |
| Operator present | Fisher p = 0.09 | V 0.04 | OR 1.44 (0.96-2.15) |
| Hour | linear p = 0.31 | r 0.03 | not linear: night 21-2 h 14.6% vs 9.0% (OR 1.73, p = 0.001) |
| Weather | p = 0.34 | V 0.05 | only partly cloudy lower (OR 0.49, 0.24-0.99) |
| Movement | p = 0.44 | V 0.09 | no clear level |
| Company | p = 0.70 | V 0.09 | Waymo 11%, Zoox 13%, Avride 5% |
| Speed | logistic p = 0.93 | r 0.00 | flat: 11% at 0 mph, 8-12% elsewhere |
| Within ODD, month | p = 1.0; r 0.02 | 0.01; 0.02 | dropped on 5 Dec |

**Conclusion:** The crash partner is the strongest predictor, then the two contact-area counts, road type (parking lots) and model year. Hour matters only as night against day. Speed, weather, movement and company show no crude link.

### C3, predictors against each other and within groups
**Observation:** Strong pairs: company - operator present V 0.78; partner - partner contact areas eta 0.73 (fixed objects always 0); movement - speed 0.63; road - speed 0.51; company - model year 0.41; company - ADS contact 0.42. Numeric correlations all weak (largest Spearman -0.25). GVIF^(1/(2df)) at most 2.01 (partner contact areas).
**Statistical evidence (strata):**
- No odds ratio changes direction after splitting by company, year or partner: **no Simpson's paradox**.
- Stable effects: vulnerable road user (MH 7.25 by company, 6.81 by year), parking lot (0.09), contact areas, model year (1.86 by company).
- **Confounding:** operator present, crude 1.44 (0.96-2.15), within company 1.98 (1.12-3.49), Waymo alone 2.41. The company hid the effect, because companies with an operator have fewer injuries overall.
- **Interactions with the partner** (Breslow-Day p < 0.05): operator present (light vehicle 0.93, other partners 4.71); ADS contact 2+ (light vehicle 4.45, other 0.44); partner contact 2+ (4.05 vs 29.4).
- Model year weakens within Waymo (1.41, 0.65-3.03): partly a company effect.
**Conclusion:** No collinearity problem, but company and operator carry much the same information; company must stay as an adjustment variable when operator is studied. The partner changes the size of three effects, which the model should allow (interaction terms).

### C4, missingness
**Observation:** Each predictor has 122 missing values (7.0%); 784 records (45%) are complete; gaps do not occur together (phi at most 0.06). 13 of 132 flag tests have p < 0.05 (6.6 expected). 7 concern partner contact areas: their gaps sit in "other/unknown" partners (101 of 131, V 0.82). The other 6 are weak. Records with a gap: 9.5% injured; complete: 11.4% (p = 0.21). The 28 unknown injuries are more common for Zoox, vulnerable road users and higher speed (step 2).
**Conclusion:** The gaps of 10 predictors look MCAR; the partner-contact gaps are MAR given the partner, so the imputation model must use the partner (and speed, movement). Dropping incomplete records would lose 55%. The unknown outcome is not MCAR; a best/worst case bound (10.2% to 11.8%) is reported.

## Project questions for step 5 and the models
Five questions go into the confirmatory analysis (student, 5 Dec; each can be seen in a figure and needs a t-test, ANOVA or chi-square family test). Details in [step_5_test_plan.md](../planning/step_5_test_plan.md).
1. **Crash partner:** does the injury share differ between crash partners (vulnerable road users 49% injured, OR about 7)? Follow-up: does it hold after adjusting for the rest?
2. **Crash extent:** do more contact areas (ADS 2+, partner 2+) go with more injuries, and does this differ by partner?
3. **Place and time:** are parking lots safer, and is night (21-2 h) riskier? (the night band was chosen after looking at the data, so it is also checked on the archive file)
4. **Vehicle age:** do injured crashes involve older model years? (Welch t-test; company as a block)
5. **Speed:** is the ADS speed linked to injury (Welch t-test), and does it differ by road type (one-way ANOVA)? (51% of the ADS vehicles were stopped, i.e. hit by others; the other vehicle's speed is not in the data)

Moved to checks: the **safety operator** within a company (confounding by company, interaction with the partner) is tested with Cochran-Mantel-Haenszel and Simpson's tables; weather, movement and company go to the feature-selection filter in step 6.

## Variables: keep, group or drop
| Variable | Proposal | Reason |
|---|---|---|
| Crash partner | keep | strongest link |
| Partner, ADS contact areas | keep (2+ indicators or counts) | clear trend; the link is in the tail |
| Road type | keep, grouped (street, intersection, parking, other) | parking lots |
| Model year | keep (or "2023 or older" flag) | trend, partly company |
| Operator present | keep with company | hidden effect within company |
| Company | keep as adjustment, grouped (Waymo, Zoox, other) | confounder of operator; 15 rare companies |
| Hour | keep only as a night flag | not linear, circular |
| **Weather** | **drop candidate** | weakest categorical link (V 0.05, p = 0.34), no confounding role; the course allows at most five categorical variables |
| **Movement** | **drop candidate** (or grouped) | p = 0.44; its information overlaps with speed (eta 0.63) |
| **Speed** | **drop candidate** | no link (r 0.00); keep only if the feature selection wants it |
| Within ODD, month | dropped | no link, Within ODD almost constant |
Final choice after the feature selection (step 6); the student decides.

## Limitations
- 178 injuries; small groups (vulnerable road users 41-47) have wide intervals.
- Many tests: some p-values below 0.05 are expected by chance.
- Strata use two levels (Waymo/other, 2025/2026, light vehicle/other); finer strata are too small.
- Reports are not a random sample of crashes, so the links hold for reported crashes only.
- The night band and other cut points were chosen after looking at the data.

## Likely oral questions
1. Is there a Simpson's paradox? No: no odds ratio changes direction within company, year or partner. But the operator effect is hidden by the company (confounding).
2. Difference between confounding and interaction? Confounding: the crude and adjusted odds ratios differ, the stratum odds ratios agree (operator by company). Interaction: the stratum odds ratios differ from each other (operator by partner, Breslow-Day p < 0.001).
3. Why does speed show no link? Half the ADS vehicles were stopped and were hit by other vehicles, whose speed is not recorded.
4. Why keep company although it is not linked to injury? It changes the operator effect from 1.44 to 1.98.
5. Why is hour useful only as night? The log-odds are high at both ends of the day, which a straight line cannot show.
6. Are the gaps MCAR? Ten predictors look MCAR; partner contact areas depend on the partner (MAR).
7. Why not drop incomplete records? Only 45% are complete.
