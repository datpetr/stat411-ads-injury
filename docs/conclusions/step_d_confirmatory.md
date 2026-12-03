# Step D conclusion: confirmatory tests

Status: done (3 December 2026). Plan: `docs/planning/step_d_test_plan.md` (approved by the student before the final run). Notebook: `notebooks/step_d_confirmatory.ipynb`. Code: `src/07_assumptions.py` (checks, run first), `src/09_bootstrap_transform.py` (transformations), `src/08_confirmatory.py` (tests, blocking), `src/10_simpson.py` (Simpson's paradox), `src/11_robustness.py` (follow-ups, sensitivity, power), `src/12_replication.py` (archive file), `src/13_interactions.py` (interactions), `src/confirm_tests.py` (the 12 main tests as one function; reproduces `08` exactly). Tables: `reports/tables/07_assumptions.csv`, `08_tests.csv`, `09_transformations.csv`, `10_simpson.csv`, `10_simpson_strata.csv`, `11_adjusted_residuals.csv`, `11_trend.csv`, `11_sensitivity.csv`, `11_power.csv`, `12_replication.csv`, `13_interactions.csv`, `13_interaction_strata.csv`, `13_block_interactions.csv`, `13_model_year_by_company.csv`. Figures: `reports/figures/07_qq.*`, `09_qq_speed_transformed.*`. Data: cleaned current file, 1,716 records with known injury status, no imputed values.

## Objective
Test the questions from step C, choosing each test only after checking its assumptions (course requirement).

## Rules set by the student
1. A parametric test if its assumptions hold; otherwise resampling (bootstrap, permutation); a non-parametric rank test only if nothing else works.
2. Several groups: an omnibus test first, then follow-ups, because pairwise tests one by one raise the alpha error. Use blocking (randomized block design, Latin square) to reduce variance where possible.
3. Every count test gets an odds ratio and a measure of association that fits the scale (nominal: phi, Cramér's V; ordinal: gamma, Somers' d).
4. Check equal variances before a t-test.
5. Check for Simpson's paradox.
6. Write the test plan first, then run it.

## Order of work
1. Assumptions checked first, without testing any hypothesis.
2. Tests chosen from the checks and written into the plan; the student approved the plan.
3. Tests run; p-values of the 12 main tests adjusted with the Holm method.
4. Blocking and the Simpson's paradox check as checks (not in the Holm family).

## Definitions
- Expected count: the number of records a cell would have if the two variables were unrelated.
- Chi-square test: compares observed and expected counts; valid when expected counts are large enough.
- Fisher's exact test: computes the probability of the table directly from the counts; it is an exact permutation test.
- Cochran's rule (tables): for a table larger than 2 x 2, no expected count below 1 and at most 20% below 5.
- Cochran's rule (means): the mean of a skewed variable is close to normal if n > 25 x skew^2.
- Omnibus test: one test of all groups together; follow-ups between single groups are read only if it is significant.
- Breslow-Day test: checks that the odds ratio is the same in every stratum; needed before pooling with Mantel-Haenszel.
- Shapiro-Wilk test: tests normality. With large samples it detects even small departures, so Q-Q plots are read too.
- Levene test: tests equal variances; the median-centred version is robust to skew.
- Welch t-test: compares two means without assuming equal variances.
- Bootstrap of the difference in means: resamples each group to get an interval and a p-value for the mean difference.
- Studentized permutation test: shuffles the injury labels and recomputes the Welch t statistic; tests equal means even with unequal variances.
- Lambert W x Gaussian transform: a transform for heavy-tailed data; it estimates a tail parameter delta and removes it.
- Odds ratio (OR): odds of injury in one group divided by the odds in the other; 1 means no link.
- Phi and Cramér's V: strength of a link between nominal variables, 0 to 1. With a rare outcome they cannot get near 1.
- Gamma and Somers' d: strength of a link for an ordinal variable; gamma ignores ties, Somers' d does not.
- Blocking: adding a nuisance variable to the model so that its variation is removed from the error.
- Simpson's paradox: a link in the full data that reverses inside subgroups.
- Holm correction: adjusts p-values for the number of tests so that the chance of any false positive stays at 5%.

## Assumptions

### Independence
**Observation:** No incident ID has more than one record.
**Conclusion:** Records are treated as independent. Limit: a vehicle can be in several crashes, and NHTSA's IDs can miss links.

### Expected counts
**Observation:** All tables meet the rule except vulnerable road user against others, and road type with its 7 original levels.
**Statistical evidence:** Smallest expected counts: crash partner, 5 groups 4.5 (10% of cells below 5, Cochran met); vulnerable road user against others 4.5 (not met); road type, 7 levels 0.1 (50% below 5, not met); road type, 4 groups 4.2 (12%, met); parking 15.7; contact areas 5.7 to 9.3; speed zero 86.3.
**Conclusion:** Fisher's exact test for vulnerable road users. Road type grouped by meaning into 4 groups before testing (parking: lot and garage; street and other: street, traffic circle, unpaved road; intersection; highway); the 7 levels as a sensitivity check with a resampled p-value. Chi-square for the rest.

### Same odds ratio across crash partners
**Observation:** Small partner groups make the odds ratios differ (for example "Other/unknown": 1 of 1 injured with 2 or more partner contact areas, 0 of 138 without).
**Statistical evidence:** Breslow-Day p = 0.054 for ADS contact areas and p < 0.001 for partner contact areas.
**Conclusion:** No pooled test by crash partner. Contact areas are tested within light-vehicle crashes, which hold 54 of 90 and 48 of 56 records with 2 or more areas, and over all records.

### Normality, sample size and equal variances
**Observation:** The Q-Q plots depart clearly from the line: model year forms steps, hour is flat at both ends, moving speed curves upward. The groups are large enough for the means to be close to normal. Levene rejects only for hour, but model year has a wider spread in the small injury group.
**Statistical evidence:** Shapiro-Wilk p below 0.00001 in every group. Skewness: model year -2.58 (injury) and -2.00, hour -0.41 and -0.31, moving speed 1.27 and 1.69. Large-sample rule: model year needs 167 injury records and has 178; hour needs 4; moving speed needs 40 and 72, has 81 and 751. Levene: model year p = 0.13 (SD 1.44 and 1.08), hour p = 0.007, moving speed p = 0.81.
**Conclusion:** Parametric test allowed through the CLT (rule 1). **Welch's t-test for all three** (decided by the student): with groups of 178 and 1,538 and the wider spread in the small group, Student's t rejects too often (model year p = 0.003 against Welch 0.019), and Levene misses the spread difference because model year has few distinct values. Speed is split into zero against moving, and speed among moving records.

### Could a transformation make the data normal?
**Observation:** No transform (log, Yeo-Johnson, Lambert W, log then Lambert W) makes model year, hour or moving speed normal. Lambert W fixes the tails of moving speed but not the skew; after the log the tails are light, so delta = 0. Hour has light tails (delta 0). Model year has 8 distinct values: its problem is steps, not tails, and delta runs to the upper limit (10).
**Statistical evidence:** Moving speed: kurtosis 6.16 before and 3.00 after Lambert W (delta 0.14), skew 0.62 and 0.96, Shapiro-Wilk p = 0.0003 and below 0.0001. Model year: kurtosis 12.6 before, 4.3 after. After every transform the no-injury group has Shapiro-Wilk p below 0.0001.
**Conclusion:** Not needed: the t-test rests on the CLT, not on normal data.

## Results

| Question | Test | Statistic | p | Holm p | OR or difference | Association |
|---|---|---|---|---|---|---|
| Crash partner, 5 groups (omnibus) | chi-square, df 4 | 100.84 | 6.5e-21 | 7.8e-20 | | V 0.24 |
| Vulnerable road user against others | Fisher exact | | 9.7e-11 | 1.1e-09 | OR 9.22 (4.96 to 17.14) | phi 0.20 |
| Road, 4 groups (omnibus) | chi-square, df 3 | 12.66 | 0.0054 | 0.027 | | V 0.09 |
| Parking against other roads | chi-square, df 1 | 12.54 | 0.0004 | 0.0024 | OR 0.16 (0.05 to 0.51) | phi 0.09 |
| 2+ ADS contact areas, all | chi-square, df 1 | 17.16 | 3.4e-05 | 0.00024 | OR 2.85 (1.70 to 4.77) | phi 0.10; gamma 0.49, Somers' d 0.13 |
| 2+ ADS contact areas, light vehicle | chi-square, df 1 | 33.87 | 5.9e-09 | 5.3e-08 | OR 4.88 (2.73 to 8.75) | phi 0.17; gamma 0.67, Somers' d 0.25 |
| 2+ partner contact areas, all | chi-square, df 1 | 39.99 | 2.6e-10 | 2.6e-09 | OR 5.28 (2.98 to 9.34) | phi 0.15; gamma 0.27, Somers' d 0.06 |
| 2+ partner contact areas, light vehicle | chi-square, df 1 | 26.21 | 3.1e-07 | 2.5e-06 | OR 4.46 (2.40 to 8.29) | phi 0.15; gamma 0.65, Somers' d 0.23 |
| Speed 0 against moving | chi-square, df 1 | 0.71 | 0.40 | 0.73 | OR 1.14 (0.84 to 1.56) | phi 0.02 |
| Model year | Welch t, df 201 | -2.36 | 0.019 | 0.078 | -0.26 years (-0.48 to -0.04) | |
| Hour | Welch t, df 210 | 0.91 | 0.36 | 0.73 | +0.51 hours (-0.60 to 1.62) | |
| Moving speed | Welch t, df 100 | 1.39 | 0.17 | 0.50 | +1.99 mph (-0.84 to 4.82) | |

Sensitivity (not in the Holm family): road type, 7 original levels: chi-square 15.13, df 6, resampled p = 0.041.

Checks for the numeric tests (not in the Holm family):

| Variable | Levene p | Student t p | Bootstrap p | Skew of bootstrap differences | Studentized permutation p |
|---|---|---|---|---|---|
| Model year | 0.13 | 0.0033 | 0.019 | -0.19 | 0.025 |
| Hour | 0.007 | 0.32 | 0.37 | -0.05 | 0.36 |
| Moving speed | 0.81 | 0.18 | 0.16 | 0.09 | 0.18 |

A plain permutation of the raw difference gives 0.005 for model year: like Student's t, it treats the spreads as equal.

### Reading the strength
- Odds ratios: vulnerable road user 9.2 is large; contact areas 4.5 to 5.3 within light vehicles are medium to large; parking 0.16 (1 / 6.2) is medium to large (scale about 1.7, 3.5, 6.7).
- Phi and V are all small or negligible (0.02 to 0.24). With a 10% injury share phi cannot get near 1, so it understates the link.
- Gamma 0.65 to 0.67 within light vehicles is strong: more contact areas go clearly with more injuries. Over all records gamma for partner contact areas is only 0.27, because records with 0 partner areas (mostly fixed objects and unknown partners) do not follow the order.

### Crash partner
**Observation:** 21 of 43 crashes with a vulnerable road user involve an injury (49%), against 157 of 1,673 others (9.4%).
**Conclusion:** The injury share differs significantly between crash partners, most of all for vulnerable road users (large OR).

### Road type
**Observation:** Parking places 3 of 151 (2.0%); highway 4 of 40 (10%); intersection 39 of 337 (11.6%); street and other 132 of 1,187 (11.1%).
**Conclusion:** The omnibus test is significant after Holm, so the follow-up may be read: parking places have a significantly lower injury share. With the 7 original levels the omnibus test is weaker (resampled p = 0.041) because the tiny levels add degrees of freedom.

### Contact areas
**Observation:** Within light-vehicle crashes: 20 of 54 (37.0%) against 122 of 1,135 (10.7%) for ADS contact areas; 17 of 48 (35.4%) against 125 of 1,141 (11.0%) for partner contact areas.
**Conclusion:** Two or more contact areas go with significantly and strongly more injuries, also with crash partner held fixed at light vehicle.

### Speed, model year and hour
**Observation:** Stopped 11.0% (97 of 884) and moving 9.7% (81 of 832). Means (injury against no injury): model year 2023.76 and 2024.02; hour 13.26 and 12.75; moving speed 14.81 and 12.82 mph.
**Conclusion:** No significant difference after the Holm correction. Model year comes closest (a quarter of a year older in injury crashes, significant only before Holm), but this is a Zoox effect, not a general one (see Interactions).

## Blocking
A randomized block design or a Latin square cannot be used as a design: the data are observational and injury is an outcome, not an assigned treatment. The analysis side was used: a block factor in a linear model with robust (HC3) errors. With two groups, one-way ANOVA equals the t-test (F = t^2).
**Observation:** Company explains 19% of the variance of model year, road type 30% of moving speed; nothing explains hour (at most 1%).
**Statistical evidence:** Model year blocked by company: residual SD 1.12 to 1.02; difference -0.20 (-0.40 to -0.01), p = 0.039. Moving speed blocked by road type: residual SD 12.6 to 10.6; difference +0.96 (-1.75 to 3.66), p = 0.49.
**Conclusion:** Blocking makes the comparisons more precise and shrinks both differences: part of the model-year difference is a company difference, part of the speed difference a road-type difference. Neither is significant after Holm. The block analysis assumes no injury x block interaction; this holds for speed but not for model year (see Interactions), so for model year the differences are reported by company.

## Simpson's paradox
Crude odds ratio against odds ratios in strata of a likely confounder (`src/10_simpson.py`). A stratum counts as reversed only if its 95% interval excludes 1 on the other side; strata with fewer than 5 injuries are not interpreted.

| Association | Strata | Crude OR | Pooled (Mantel-Haenszel) OR | Change | Breslow-Day p | Reversed |
|---|---|---|---|---|---|---|
| Vulnerable road user | company | 9.22 | 9.46 (5.07 to 17.65) | +3% | 0.51 | no |
| Parking | company | 0.16 | 0.16 (0.05 to 0.51) | 0% | 0.40 | no |
| Parking | crash partner | 0.16 | 0.22 (0.06 to 0.77) | +36% | 0.74 | no |
| 2+ ADS contact areas, light vehicles | company | 4.88 | 8.39 (4.25 to 16.56) | +72% | 0.45 | no |
| 2+ partner contact areas, light vehicles | company | 4.46 | 6.29 (3.19 to 12.40) | +41% | 0.55 | no |
| Speed 0 | company | 1.14 | 1.13 (0.82 to 1.54) | -2% | 0.76 | no |
| Speed 0 | crash partner | 1.14 | 1.04 (0.75 to 1.45) | -9% | 0.88 | no |

**Observation:** No association reverses. Parking is confounded by crash partner (56 of 151 parking records involve a fixed object or animal, which rarely cause injury). Contact areas are confounded by company in the other direction: other companies report 2 or more contact areas more often (33 of 198 light-vehicle crashes against 21 of 991 for Waymo) but have fewer injuries overall (8% against 13%).
**Conclusion:** No Simpson's paradox. The parking effect is partly explained by crash partner but stays below 1; the contact-area link is stronger within companies than in the pooled data.

## Follow-ups, robustness and replication (test plan, Step 7)
Added after a review of the first run found gaps; approved by the student before running. The 12 main tests and their Holm family did not change.

### Follow-up of the omnibus tests: adjusted residuals
**Observation:** Crash partner: more injuries than expected with vulnerable road users (adjusted residual +8.4) and light vehicles (+3.2); fewer with heavy vehicles (-3.8, 7 of 221) and other/unknown partners (-3.9, 1 of 139); fixed objects -1.8. Road group: only parking (-3.5); highway -0.1, intersection +0.8, street and other +1.5.
**Statistical evidence:** Bonferroni cut-offs 2.58 (5 groups) and 2.50 (4 groups).
**Conclusion:** Heavy-vehicle crashes are also significantly less often injury crashes; the road-type effect is only parking.

### Trend test for contact areas
**Observation:** The injury share rises over 0, 1, 2+ contact areas in all four comparisons. Few records have 0 areas (4 to 6), except partner contact areas over all records (264).
**Statistical evidence:** Cochran-Armitage z = 4.20 (ADS, all), 5.79 (ADS, light vehicle), 3.36 (partner, all), 5.10 (partner, light vehicle); all p < 0.001.
**Conclusion:** The contact-area result does not depend on the 2+ cut-off taken from the exploratory analysis.

### Sensitivity reruns
**Observation:** The 12 main tests were rerun without the 16 speed and movement contradictions, without the 51 verified-not-engaged records, and with the 28 unknown injury statuses counted all as injuries and all as no injury. All 48 reruns keep the direction; 47 keep the conclusion.
**Statistical evidence:** The one change: with all 28 unknown as injuries, model year -0.34 years, Holm p = 0.012. Largest odds-ratio changes about 14% (vulnerable road users 9.2 to 7.9 with all unknown as no injury; parking 0.16 to 0.14 with all as injury). Without the 51 records the moving-speed difference falls by 29% (2.0 to 1.4 mph), still not significant.
**Conclusion:** The results do not depend on the contradictory records, the possibly human-driven records or the unknown injuries. Model year is fragile (9 of the 28 unknown statuses are Zoox records).

### Power of the non-significant tests
**Observation:** Smallest difference detectable with 80% power at alpha 0.05: model year 0.31 years (found 0.26), hour 1.6 hours (found 0.5), moving speed 4.0 mph (found 2.0), stopped against moving an odds ratio below 0.60 or above 1.52 (found 1.14).
**Conclusion:** "Not significant" here means no evidence for differences of about these sizes; smaller ones cannot be ruled out. After Holm the detectable sizes are larger.

### Replication on the archive file
The hypotheses came from the exploratory analysis of the current file, so its p-values are too optimistic. The archive file holds other crashes (2021 to 2025; 1,466 records with known injury, 140 injuries; no crash in both files). Same 12 tests, same code, own Holm family; Breslow-Day by file for the 2 x 2 tests.

| Question | Current | Archive | Archive Holm p | Breslow-Day p (files) | Verdict |
|---|---|---|---|---|---|
| Crash partner, 5 groups | V 0.24 | V 0.22 | < 0.0001 | | replicated |
| Vulnerable road user | OR 9.22 | OR 6.35 (3.78 to 10.65) | < 0.0001 | 0.36 | replicated |
| Road, 4 groups | V 0.09 | V 0.10 | 0.013 | | replicated |
| Parking | OR 0.16 | OR 0.18 (0.04 to 0.73) | 0.021 | 0.92 | replicated |
| 2+ ADS contact areas, all | OR 2.85 | OR 2.23 (1.53 to 3.27) | 0.0002 | 0.46 | replicated |
| 2+ ADS contact areas, light vehicle | OR 4.88 | OR 3.39 (2.20 to 5.21) | < 0.0001 | 0.32 | replicated |
| 2+ partner contact areas, all | OR 5.28 | OR 3.64 (2.51 to 5.30) | < 0.0001 | 0.28 | replicated |
| 2+ partner contact areas, light vehicle | OR 4.46 | OR 4.40 (2.88 to 6.73) | < 0.0001 | 0.97 | replicated |
| Speed 0 against moving | OR 1.14 | OR 0.51 (0.36 to 0.73) | 0.0009 | 0.0007 | archive finds the opposite effect |
| Model year | -0.26 years | -0.57 years (-0.97 to -0.17) | 0.021 | | archive finds an effect, same direction (a Zoox effect in both files, see Interactions) |
| Hour | +0.51 hours | +0.14 hours | 0.80 | | no effect in either file |
| Moving speed | +2.0 mph | -2.5 mph | 0.23 | | no effect in either file |

**Observation:** All 8 significant results replicate with similar sizes. Stopped vehicles: archive 7.1% injured (of 841) against 13.1% moving (of 612); current 11.0% against 9.7%.
**Conclusion:** The main findings hold on independent crashes, so they are not an artefact of testing on the data that suggested them. The stopped-or-moving link differs between the files; the change in reporting rules is a possible reason that cannot be tested, so no conclusion is drawn. Model year points the same way in both files, but the interaction check shows that this is a Zoox effect in both.

### Interactions (test plan, item 7.8)
`src/13_interactions.py`. Each of the 6 significant 2 x 2 results split by company, crash partner, road group, stopped or moving, and year of the crash (except the variable that defines the result): 26 splits. Odds ratio per stratum, Breslow-Day (size), Gail-Simon (direction, crossover), Holm over each set. Strata with fewer than 5 injuries or an empty row are shown but not tested.
**Observation:** No result flips direction in any stratum. The smallest Breslow-Day p is 0.059 (ADS contact areas over all records, by crash partner; Holm 1.0). There, the vulnerable-road-user and fixed-object strata have odds ratios below 1 (0.33 and 0.76), but they rest on 1 and 9 records with 2 or more contact areas, none injured, with intervals from 0.01 to 14.
**Statistical evidence:** All Gail-Simon p >= 0.50 and all Holm-adjusted Breslow-Day p = 1.0. Stratum odds ratios, for example: vulnerable road user 6.4 to 10.6 by company, 7.7 to 11.9 by year; parking 0.08 to 0.31 by year; partner contact areas within light vehicles 3.1 to 5.0 by year.
**Conclusion:** No interaction found; the six results hold in every subgroup with enough data. Many strata are small, so this is no evidence of an interaction, not proof that there is none.

**Blocked means: injury x block interaction** (robust Wald test, blocks with at least 2 records in each injury group).
**Observation:** Moving speed x road type: chi-square 4.6, df 2, p = 0.10 (highway -10.8 mph with 35 records, intersection +6.1, street +0.2): no significant interaction. Model year x company: chi-square 13.6, df 5, p = 0.019: the difference is Zoox -3.43 years (84 records), all other companies between -0.08 and +0.34, Waymo -0.01.
**Statistical evidence:** Welch t for model year (`13_model_year_by_company.csv`): current file, all companies -0.26 (p = 0.019), without Zoox -0.05 (p = 0.51), Waymo only -0.01 (p = 0.91), Zoox only -3.43 (p = 0.004; model years 2017 and 2019: 8 of 28 injured, 2024 and 2026: 3 of 56). Archive: all -0.57 (p = 0.005), without Zoox -0.09 (p = 0.57), Waymo only -0.02 (p = 0.90); Zoox there had an old fleet (mean model year about 2018) and a high injury share (24 of 90, 27%).
**Conclusion:** There is no general link between model year and injury. In both files the model-year result comes from Zoox: older Zoox vehicles in the current file, and in the archive an old Zoox fleet with many injuries, which makes the pooled difference a between-company effect. This is the confounding pattern that Simpson's paradox warns about, found here for a numeric variable. The archive "replication" of model year is therefore not a replication of a model-year effect.

## Decisions for modelling
- Keep crash partner (vulnerable road user as its own level) and road type in 4 groups (parking, street and other, intersection, highway).
- Keep the contact area variables, but note that they describe damage and may partly reflect crash severity. The report must say this when the model coefficients are read.
- Company should be in the model or checked as a confounder (it changes the contact-area results and explains the model-year result).
- Speed, model year and hour may still enter the model; the tests give no support for a link on their own. Model year should not be read without company (Zoox).
- The archive file is a possible external test set for the model in step G, with the reporting-rule caveat.

## Limitations
- Associations among reported crashes, not causes.
- Each test looks at one variable at a time; step F fits them together.
- The contact-area result within light-vehicle crashes does not cover the other partner groups, which are too small.
- Hour is cyclic (23 is next to 0); the mean treats it as linear.
- The road groups were chosen by meaning, but after the exploratory analysis had shown the parking result; the 7-level test is given as a check, and the archive replicates the result.
- Records are clustered by company (Waymo 83%), and reporting practice differs by company; the Simpson check by company covers part of this, step F can model it.
- The archive replication shares the data source and the cleaning code, so it does not rule out a bias common to all SGO reports.

## Likely oral questions
1. Why check assumptions before choosing a test? A test whose assumptions fail can give wrong p-values; the course requires showing the checks.
2. Why Fisher's exact test for vulnerable road users? The expected number of injuries in that group is 4.5, below 5.
3. The data are not normal; why a t-test? The t-test needs normal means, not normal data. With 178 and 1,538 records the CLT holds (n > 25 x skew^2), and the bootstrap differences are nearly symmetric.
4. Why Welch and not Student? Very unequal groups and a wider spread in the small group make Student's t reject too often (model year 0.003 against 0.019). Levene missed it because model year has few distinct values.
5. Why an omnibus test before parking against the rest? Testing groups one by one raises the alpha error; the follow-up came from our own EDA.
6. Why group road type? Three levels had 1 to 5 records, so the chi-square approximation failed and the extra degrees of freedom only add noise. The groups follow meaning (parking places together).
7. Why are phi and V small when the odds ratios are large? With a 10% injury share phi cannot reach 1; the odds ratio does not depend on the share.
8. Why gamma for contact areas? The number of contact areas is ordered (0, 1, 2+), so an ordinal measure uses that order.
9. Why not a randomized block design or a Latin square? They are designs for experiments where treatments are assigned at random; here nothing was assigned. A block factor in the model is the analysis counterpart.
10. Is there a Simpson's paradox? No reversal in any stratum; parking is partly confounded by crash partner, and the contact-area link is stronger within companies.
11. Why not a rank test (Mann-Whitney)? Our rule is parametric first, resampling second, rank tests last; a rank test compares whole distributions, not means.
12. Why the Holm correction? With 12 tests the chance of at least one false positive is much higher than 5% without it.
13. Are contact areas a cause of injury? No conclusion about causes; they may be part of the crash severity.
14. You tested hypotheses on the data that suggested them. Are the p-values valid? They are too optimistic, so we repeated the tests on the archive file, which holds other crashes; all 8 significant results replicate.
15. Which crash partners differ? Adjusted residuals: vulnerable road users and light vehicles have more injuries than expected, heavy vehicles and other/unknown partners fewer.
16. Does "not significant" mean speed does not matter? No: the test could only detect differences of about 4 mph among moving vehicles; smaller ones cannot be ruled out.
17. Do the 51 possibly human-driven records or the 28 unknown injuries change anything? No conclusion changes, except that model year becomes significant if all 28 unknown were injuries.
18. Why does stopped against moving differ between the files? We cannot tell; the reporting rules changed between the files, so no conclusion is drawn.
19. Did you check for interactions? Yes: 26 splits of the 6 significant results by company, crash partner, road group, stopped or moving, and year; no flip (Gail-Simon) and no difference in size (Breslow-Day after Holm).
20. Are older vehicles more often in injury crashes? Not in general: the difference comes from Zoox alone in both files; without Zoox, or within Waymo, there is none. The block design's no-interaction assumption fails for model year.
