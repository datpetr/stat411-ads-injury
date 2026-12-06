# Step 5 conclusion: confirmatory tests

Status: done (6 December 2026). Plan: [step_5_test_plan.md](../planning/step_5_test_plan.md) (replaces the 3 December analysis on the cleaned data without imputation).
Notebook: `notebooks/07_step5_confirmatory.ipynb`.
Code: `src/step5a_assumptions.py`, `step5a2_clt_transforms.py`, `step5b_tests.py`, `step5c_confounding.py`, `step5c_archive.py`, `step5c_robust.py`, `step5d_figure.py`.
Tables: `reports/tables/5a_*` to `5c_*`. Figures: `reports/figures/step5_tests/`; report figure `report/figures/r_replication.pdf`.
Data: 1,716 records with known injury (178 injured), 20 MICE sets pooled (Rubin, D2, median p); the 28 unknown injuries left out.

## Objective
Test the five questions from the EDA after the assumptions are checked and shown (course guideline D), and check confounding, Simpson's paradox, replication and robustness.

## Rules set by the student
1. Parametric test if its assumptions hold, then resampling, rank tests last.
2. Several groups: omnibus test first, follow-ups with Holm; blocking in the analysis.
3. Every count test has an odds ratio and phi / V (gamma, Somers' d for ordered levels).
4. Equal variances checked; Monte Carlo chi-square if Cochran's rule fails; independence tested; CMH for the Simpson checks.

## Definitions
- Welch t-test: t-test that does not assume equal variances.
- Welch's ANOVA, Games-Howell: ANOVA and pairwise tests without equal variances.
- Central limit theorem (CLT): means of large samples are close to normal even if the data are not.
- Bootstrap: resample the data with replacement to see how a statistic varies.
- Permutation test: shuffle the group labels to get the p-value under "no difference".
- Holm: step-down correction for many tests.
- Cochran-Mantel-Haenszel (CMH): tests a link inside strata and gives one Mantel-Haenszel (MH) odds ratio; Breslow-Day: are the stratum odds ratios equal?; Gail-Simon: does the direction change in some stratum?
- D2 rule: pools chi-square statistics over imputed sets; Rubin's rules pool estimates.

## What was done and what was found

### Assumptions (5a, 5a2)
| Test | Assumption | Result | What we did |
|---|---|---|---|
| Chi-square | expected counts | all tables meet the rule | chi-square, no Fisher / Monte Carlo needed for the main tests |
| Welch t (Q4, Q5a) | normal means | Shapiro-Wilk rejects (p < 0.001) in every group; no transform fixes it; large-sample rule met | CLT checked by simulation: 5.2% to 5.4% rejections under H0, bootstrap means normal |
| Welch t | equal variance | model year Levene p 0.021 (SD ratio 1.40); speed p 0.61 | Welch t needs none |
| Welch ANOVA (Q5b) | equal variance | Levene p < 0.001, SD ratio 5.8 (1.45 on log scale); no transform helps | Welch ANOVA 5.4% under H0; ordinary F 20% |
| All | independence | Durbin-Watson 1.93; runs test p 0.013 (Waymo 0.002); injury share drifts 12.5% to 7.5% to 12.9% | limitation; clustered errors as a check |
| Blocking | no interaction | model year x company p 0.010; speed x road p 0.94 | model year reported by company |
Transforms tried: sqrt, log(x+1), cube root, 1/(x+1), arcsinh, Box-Cox, Yeo-Johnson, normal scores. For model year (vehicle age) sqrt, log and cube root equalise the variance (Levene p 0.41 to 0.82), for moving speed none does (best SD ratio 1.5), none gives normality.

### Tests (5b), Holm over 14
| Question | Result | Strength |
|---|---|---|
| Q1 crash partner, 5 groups | chi-square 94.6, df 4, p < 0.0001 | V 0.23 |
| vulnerable road user vs light vehicle | OR 6.7 (3.6 to 12.7), Holm < 0.0001 | phi 0.19 |
| heavy vehicle | OR 0.27 (0.12 to 0.57), Holm 0.002 | phi 0.10 |
| fixed object | OR 0.44 (0.20 to 0.97), Holm 0.11 | not significant |
| other/unknown | OR 0.06 (0.01 to 0.47), Holm 0.001 | phi 0.11 |
| Q2 ADS contact 2+ | OR 2.7 (1.6 to 4.5), Holm 0.002 | phi 0.09 |
| partner contact 2+ | OR 4.5 (2.5 to 8.1), Holm < 0.0001 | phi 0.14 |
| partner contact trend | p 0.22 (Holm 0.44), gamma 0.09 | no trend: "0 areas" is not the safest |
| Q3 road group | chi-square 15.7, df 3, Holm 0.009 | V 0.10 |
| parking lot vs other roads | OR 0.07 (0.01 to 0.47), Holm 0.001 | phi 0.10 |
| night (21-2 h) | OR 1.69 (1.19 to 2.40), Holm 0.017 | phi 0.08 |
| Q4 model year | -0.31 years (-0.55 to -0.08), Welch p 0.009, Holm 0.036; bootstrap -0.56 to -0.09; permutation p 0.0097 | g -0.28 |
| Q5a speed | +0.3 mph (-1.4 to 2.0), p 0.72; permutation 0.70; log scale 0.96 | g 0.03 |
| Q5b moving speed by road | Welch ANOVA p < 0.0001; permutation p 0.0002 | eta^2 0.28 |
Games-Howell: parking lot 7 mph slower than street and intersection, other roads 28 mph faster, street = intersection (p 1.0). The ADS trend was dropped (no "0 areas" level, so it repeats Q2a).

### Confounding and interactions (5c part 1)
- No Simpson's paradox: no odds ratio changes direction in a stratum with data (Gail-Simon p at least 0.065).
- Stable: vulnerable road user (MH 7.2 by company, 6.7 by year), partner contact 2+, night (MH 1.68 by company, 1.61 by partner).
- Operator present: crude 1.33 (0.89 to 1.99), MH by company 1.93 (1.13 to 3.31, CMH p 0.014): confounded by company; by partner: light vehicle 0.90, other 3.76 (Breslow-Day p 0.001).
- ADS contact 2+ depends on the partner (light vehicle 4.3, other 0.4; Breslow-Day p 0.010). Parking lot mild confounding (crude 0.07, MH 0.10 to 0.11).
- Model year: other companies -1.59 years (p 0.009), Waymo -0.07 (p 0.44); with company as a block -0.30 (p 0.014). Night: Waymo 1.85, other companies 0.88 (27 injuries).
- Clustered standard errors (19 companies, Waymo 83%): only operator changes significance; unreliable with so few clusters, so ordinary errors are the main result.

### Replication and robustness (5c parts 2 and 3)
- Archive file (1,466 known injuries, 140 injured): 8 of 14 replicate (partner, vulnerable road user, ADS 2+, partner 2+, road group, parking lot, model year (-0.57 years), speed by road). Night does not (OR 0.92, p 0.70). Heavy vehicle: same direction, Holm 0.061. Other/unknown: OR 0.64, so the 0.06 is specific to the current file. Fixed object not significant in either. Partner-contact trend significant only in the archive (Holm 0.018).
- 773 complete records (88 injured): same direction, fewer significant (low power); vulnerable road user Holm 0.12.
- Unknown injuries all injured or all not injured: all conclusions stay except model year (significant only if all injured, Holm 0.040); night borderline (0.053 to 0.065).
- Power (80%, alpha 0.05): speed detects 2.4 mph (d 0.22), model year 0.25 years, fixed object about OR 0.49. Pooling the 20 sets gives smaller p-values than set 1 alone (night 0.017 against 0.061; model year 0.036 against 0.116).

## Conclusions
- **Strong and replicated:** crash partner (vulnerable road users, then light vehicles, heavy vehicles lower), 2+ contact areas, parking lots, speed differences between road types.
- **Moderate:** model year (older vehicles; comes from the non-Waymo companies, replicated in the archive, but not stable under every scenario).
- **Exploratory:** night (post hoc band, not replicated, weak outside Waymo).
- **No evidence:** speed against injury (an effect of 2.4 mph or more is unlikely), fixed objects, partner-contact trend.
- **Check, not a main test:** the operator effect is hidden by the company and depends on the partner; a model needs company and an operator x partner term.

## Limitations
- 178 injuries; small strata (fewer than 5 injuries) shown, not read.
- Hypotheses came from the same data: the archive replication is the independent check.
- Order of records is only a proxy for time; clustered errors unreliable with 19 clusters.
- Reports are not a random sample of crashes; associations, not causes.
- Pooling over MICE sets: the D2 rule is approximate for small df.

## Likely oral questions
1. The data are not normal; why use a t-test? The CLT holds: under H0 the Welch test rejected 5.2% to 5.4%, and the bootstrap means were normal; permutation and bootstrap agree.
2. Why not transform? No transform gave normal data; the log scale made the ANOVA worse (6.9% rejections) and was used only as a sensitivity check.
3. Why Welch's ANOVA? Variances differ (SD ratio 5.8); ordinary F rejected 20% when H0 was true.
4. Why Holm? Many tests; it controls the family error and is more powerful than Bonferroni.
5. Why is night only exploratory? It was found by looking, and the archive gives OR 0.92.
6. Simpson's paradox? None: no odds ratio changes direction. The operator effect is confounded by company.
7. Why pool 20 imputed sets? One set ignores the imputation uncertainty; Rubin's rules and the D2 rule give correct p-values.
8. Why is phi small while the odds ratio is large? Only 10% of records are injured, so phi cannot get near 1.
