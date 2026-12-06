# Step 5: confirmatory test plan (on the imputed data)

Written 5 December 2026, before any test is run, for the student to review. Replaces
[step_d_test_plan.md](step_d_test_plan.md) (2-3 Dec, data before the gaps and the new EDA);
the student's rules below are unchanged. Planned code: `src/step5a_assumptions.py`,
`src/step5b_tests.py`, `src/step5c_checks.py`; notebook `07_step5_confirmatory.ipynb`.

## What the course guideline asks (section D)
"Confirmatory data analysis for the questions raised in EDA":
1. Apply all necessary statistical tests after validating the assumptions (paired t-test, ANOVA, or their non-parametric versions).
2. Include this part in the interpretation of the visualizations to **confirm the findings**, written as one sentence with the test and the p-value: "The grades of females are significantly higher than those of males (t-test, p-value<0.0001)".
3. Parametric tests: all assumptions must be satisfied, **and shown**.

**Choice of questions (student, 5 Dec: 8 are too many, take 5).** A question is kept when (a) its result can be seen in a figure of the report (Fig. 1: link with injury and main trends; Fig. 2), and (b) it needs one of the guideline's tests: a t-test or ANOVA for a number, the course's chi-square family for categories.

| Guideline | In this plan |
|---|---|
| questions from the EDA | Q1-Q5, each shown in Fig. 1 or by the EDA |
| assumptions validated and shown | Step 2; plots and tables in the notebook, a summary in the report |
| t-test | Welch t-test (Q4, Q5) |
| paired t-test | does not apply: no record is measured twice |
| ANOVA | Q5 (moving speed by road type); with a yes/no outcome a two-group ANOVA equals the t-test (F = t^2), so ANOVA is used where a number is compared across 3 or more groups |
| non-parametric versions | resampling first, rank tests only if nothing else works (student's rule 1) |
| result sentences | every result written in the guideline's style |

## Rules set by the student
1. **Order of tests:** parametric if its assumptions hold (try a transform first); otherwise resampling (bootstrap, permutation); a rank test only if nothing else works.
2. **Several groups:** omnibus test first, then follow-ups with a correction; blocking where a nuisance variable explains much of the variance.
3. **Strength, not only p:** every count test gets an odds ratio and phi / Cramér's V (nominal) or gamma / Somers' d (ordinal).
4. **Equal variances** checked before any t-test.
5. **Simpson's paradox** checked within strata.
6. **Plan first** (this file).

## Data
- 1,716 records with known injury (178 injured); the 28 unknown are left out.
- **Every test is run on each of the 20 MICE sets and pooled:**

| Result | Pooling |
|---|---|
| log odds ratio, difference in means, model coefficients | Rubin's rules (pooled estimate, total variance, Barnard-Rubin df) |
| chi-square omnibus and F tests | D2 rule (Li, Meng, Raghunathan and Rubin, 1991): combines the 20 statistics into one F test |
| Fisher's exact and permutation p-values | median p over the 20 sets (Eekhout et al., 2017) |

- Assumption checks are made on imputed set 1 and repeated on the known values only.
- Complete records only (773) are a check, not the main result.

## Step 1. The five questions
| # | Question (what the figure shows) | H0 | EDA source |
|---|---|---|---|
| **Q1** | Does the injury share differ between crash partners? (Fig. 1b: vulnerable road users 49% injured, others 1% to 12%) | same share in all 5 partner groups | C2: V 0.24 |
| **Q2** | Do more contact areas go with more injuries? (Fig. 1b: 2 areas 19% ADS, 29% partner, against 9% to 10% with 1) | same share for 2+ and 0-1 areas; no trend over 0, 1, 2+ | C2: gamma 0.46 (ADS), 0.11 (partner) |
| **Q3** | Are parking lots safer and is night riskier? (Fig. 1b: parking lot 1% injured; night 14.6% against 9.0%) | same share across road groups; same share at night and by day | C2: road p = 0.032; night OR 1.73 |
| **Q4** | Do injured crashes involve older vehicles? (model year trend) | same mean model year in injured and not injured | C2: logistic p = 0.0002; C3: weaker within Waymo |
| **Q5** | Is the ADS speed linked to injury, and does it differ by road type? (speed r = 0.00; parking lots slow) | same mean speed (i) in injured and not injured, (ii) in all road groups | C2: r 0.00; C3: road-speed eta 0.46 |

**Moved or merged** (they stay in the analysis, but not as separate questions):
- *Operator present within company* (old Q3): becomes a confounding check with Cochran-Mantel-Haenszel by company in Step 5 below (crude 1.44 against 1.98 within company is a Simpson / confounding result, not a plot-confirmation question).
- *Weather, movement, company show no link* (old Q7): done by the chi-square filter in step 6 (feature selection), where it decides what to keep.
- *Night* joins Q3 (place and time); *speed against injury* joins Q5.

Groups fixed now, before testing: road (street, intersection, parking lot, other); company (Waymo, other) for strata; night = 21 to 2 h.

## Step 2. Assumptions to check, per test (`step5a`)
Scaling (z-scores) is not needed for any test below (tests do not change when a variable is rescaled); it belongs to step 6. **Transformations** are used here only when the normality check fails (log of speed, Yeo-Johnson for model year).

| Test (question) | Assumption | How it is checked | If it fails |
|---|---|---|---|
| **All tests** | records are independent | by design: one record per crash and vehicle. **Tested:** (a) Durbin-Watson test on the residuals of the logistic model, records ordered by crash year, month and report ID (are neighbouring crashes alike?); (b) Wald-Wolfowitz runs test on the injury sequence in the same order; (c) clustering: a logistic model with standard errors clustered by company, compared with the ordinary ones (83% of records are Waymo). The 479 identical-value records and the 8 same-time pairs are looked at again | if dependence is found: cluster-robust standard errors, and the result reported both ways; otherwise kept, stated as a limitation |
| | the sample is not random | reports are legally required crashes, not all crashes | stated: conclusions hold for reported crashes |
| | imputed data: MAR, imputation model contains the analysis variables | step 4 (Little, sensitivity); injury was in the imputation model | pooled over 20 sets; fraction of missing information shown |
| **Chi-square** (Q1 omnibus, Q2a, Q2b, Q3a, Q3c) | categories exclusive, counts not percentages | by construction | - |
| | expected counts, 2 x 2: all at least 5 | expected-count table | Fisher's exact test (Monte Carlo chi-square gives the same answer) |
| | expected counts, larger table (Cochran): none below 1, at most 20% below 5 | expected-count table | **Monte Carlo chi-square**: p-value from 10,000 simulated tables with the same row and column totals (the chi-square statistic is kept, only its distribution comes from simulation) |
| **Fisher's exact** (Q1 follow-up, Q3b) | independence only | as above | - |
| **Odds ratio, Woolf interval** | no empty cell | cell counts | add 0.5 to each cell (Haldane), say so |
| **Trend test** (Q2c) | ordered levels with scores 0, 1, 2; expected counts as chi-square | counts per level; compare with the 2+ split | report the split test only |
| **Welch t-test** (Q4, Q5a) | means are approximately normal in each group | Shapiro-Wilk and Q-Q plot per group (fail: Shapiro p < 0.001, no transform fixes it); large-sample rule n > 25 x skewness^2 (met); **CLT simulation `step5a2`**: groups centred so H0 is true, 10,000 bootstrap resamples, Welch t each time, rejection rate near 5% and bootstrap means normal (5.2% to 5.4%, W >= 0.998) | rely on the CLT (shown by the simulation); bootstrap CI and permutation p as cross-checks; log scale as sensitivity |
| | no extreme outliers | box plot, standardised values above 4 | rerun without them, show both |
| | unequal variances are allowed | Levene (median) and the SD ratio, shown | Welch is used anyway; Student's t only if equal and sizes similar |
| **One-way ANOVA** (Q5b) | residuals approximately normal | Shapiro-Wilk and Q-Q plot of the residuals (fail on raw and log scale); CLT simulation as above (Welch ANOVA 5.4% on raw scale, 6.9% on log) | rely on the CLT; raw scale; permutation F as cross-check |
| | equal variances | Levene (median), group SDs (fail: p < 0.001, SD ratio 5.8; no transform fixes it; ordinary F rejects 20% under H0) | Welch's ANOVA with Games-Howell |
| | independence, no extreme outliers | as above | permutation F test; Kruskal-Wallis last |
| **Blocking models** (Q4, Q5) | block effect is the same in both injury groups (no injury x block interaction) | interaction test | report by block; robust (HC3) errors for unequal variance |
| **Cochran-Mantel-Haenszel test** (Simpson's and confounding checks) | the odds ratio is the same in all strata (no interaction) | Breslow-Day test (and Gail-Simon for a change of direction) | no pooled odds ratio; report by stratum |
| | at least 5 injuries in each stratum; strata independent | counts per stratum | stratum shown, not read |
| **Holm correction** | none (valid for dependent tests) | - | - |
| **Null results** (Q5a) | enough power | smallest detectable difference | state "no evidence", not "no effect" |

**Already known from the earlier tests (to be rerun on this data):** vulnerable road user against others has expected count 4.5 (Fisher needed); road type has 7 levels with expected counts below 5, so 4 groups; model year, hour and speed are not normal (Shapiro-Wilk p < 0.0001) and log, Yeo-Johnson and Lambert W did not help, but the groups are large enough for the large-sample rule (model year only just: 178 injured against 167 needed).

## Step 3. Tests (`step5b`)
| # | Test | Why | Strength |
|---|---|---|---|
| Q1 omnibus | chi-square 5 x 2, df 4 | Cochran expected to hold | Cramér's V |
| Q1 follow-up | each partner against light vehicle (4 tests): chi-square or Fisher by expected counts; adjusted residuals of all 5 groups (Bonferroni cut-off 2.58) | omnibus first | OR (95% CI), phi |
| Q2a | ADS contact 2+ against 0-1: chi-square | expected counts | OR, phi |
| Q2b | partner contact 2+ against 0-1: chi-square; by partner (light vehicle / other) if Breslow-Day rejects (C3: 4.05 against 29.4) | interaction found in C3 | OR, phi |
| Q2c | Cochran-Armitage trend over 0, 1, 2+ for ADS and partner areas | ordinal; does not depend on the 2+ cut-off | gamma, Somers' d |
| Q3a | chi-square, 4 road groups x 2 (omnibus); Monte Carlo chi-square if Cochran's rule fails | Cochran | Cramér's V |
| Q3b | parking lot against other roads: Fisher's exact test | few injuries; only if Q3a is significant | OR, phi |
| Q3c | night against day: chi-square; CMH by company as a check | band chosen after the EDA, so also replicated (Step 6) | OR, phi |
| Q4 | Welch t-test, mean model year injured vs not (Rubin pooled); bootstrap percentile CI of the difference (1,000 per set, 20 sets stacked); permutation p (5,000 label shuffles of the Welch t, median over sets); log(age + 1) sensitivity; blocked check: linear model with company as block (HC3) | CLT shown by simulation; unequal SDs | difference in means (95% CI), Hedges' g |
| Q5a | Welch t-test, mean speed injured vs not; same bootstrap, permutation and log(speed + 1) checks | CLT shown by simulation | difference in means, Hedges' g |
| Q5b | **Welch's one-way ANOVA of moving speed (speed > 0) by road group**, Games-Howell pairs; permutation F (5,000 shuffles, median p) as cross-check; ordinary F shown for comparison | speed differs by road (eta^2 0.29: parking lot 5.5, street 12.4, intersection 12.2, other 40.1 mph); variances unequal | eta^2, omega^2; pairs with 95% intervals |

**Resampling used (and why):** (1) Monte Carlo / bootstrap simulation to *check* the CLT (step5a2, H0 forced true); (2) bootstrap percentile intervals for the mean differences, as a check on the Welch interval; (3) permutation tests (labels shuffled, Welch statistic) as a check on the p-values; (4) Monte Carlo chi-square only if Cochran's rule fails (not needed). The main p-value is the parametric Welch one, because its assumption (CLT) was verified; the resampling results must agree with it, else the disagreement is reported.

**ANOVA procedure (Q5b, student's rule 1):**
1. One-way ANOVA; assumptions shown: residual Shapiro-Wilk and Q-Q plot, Levene (median), group SDs and sizes.
2. Residuals not normal: try log (moving speed) or Yeo-Johnson; with large groups the F test on means is still valid (large-sample rule per group).
3. Unequal variances: Welch's ANOVA, follow-up Games-Howell; equal variances: classic F, follow-up Tukey HSD.
4. If neither holds: permutation F test (10,000 shuffles) with permutation pairwise tests (Holm); Kruskal-Wallis only as a last resort.
5. Blocking check: two-way ANOVA, moving speed ~ road + injury with the interaction (does speed differ between injured and not once the road is held fixed?). This answers Q5a for the road.
6. Imputed data: the F test on each of the 20 sets, pooled with the D2 rule; group means by Rubin's rules.

A randomized block design or a Latin square cannot be used: the data are observational and injury is an outcome, not an assigned treatment. Blocking is done in the analysis (block factor, CMH strata).

## Step 4. Multiple testing
Holm over the **14 main tests**: Q1 omnibus and 4 follow-ups (5), Q2a, Q2b and the partner-contact trend (3; the ADS trend was dropped on 6 Dec: ADS contact has no 0 level, so it repeats Q2a), Q3a, Q3b, Q3c (3), Q4 (1), Q5a and Q5b (2). Assumption checks, adjusted residuals, Breslow-Day, blocked and Simpson's tables are checks, not in the family.

## Step 5. Simpson's paradox, confounding and interactions (`step5c`)
| Result | Strata |
|---|---|
| vulnerable road user (Q1) | company; year |
| parking lot (Q3) | company; partner (light / other) |
| ADS 2+, partner 2+ (Q2) | company; partner |
| night (Q3) | company; partner |
| **operator present** (moved from the old Q3) | company (Cochran-Mantel-Haenszel); partner |
| model year, speed (Q4, Q5) | crude against blocked difference |
**Test used (student, 5 Dec): the Cochran-Mantel-Haenszel (CMH) test** for every row: it tests whether the link is still there once the stratum is held fixed (H0: common odds ratio = 1) and gives the Mantel-Haenszel odds ratio. For each: crude OR, stratum ORs, MH OR with its CMH chi-square and p, Breslow-Day (are the stratum ORs equal?). Reading: reversal of direction in strata with enough data = Simpson's paradox; crude and MH OR more than 10% apart = confounding; Breslow-Day p < 0.05 = the size depends on the stratum (report by stratum). Strata with fewer than 5 injuries shown, not read.

**Adjusted check:** the pooled logistic model of step 4d (all predictors together) shows whether each link holds when the others are held fixed.

## Step 6. Robustness and replication (`step5c`)
1. **Archive replication:** the hypotheses come from the EDA of the same data, so their p-values are too optimistic, most of all for night (band chosen after looking). The archive file (1,466 crashes with known injury, 2021-2025, no crash in both files) repeats the 14 tests with its own Holm family, on its complete records. A result replicates if it has the same direction and Holm p < 0.05.
2. **Complete records only:** the 14 tests on the 773 complete records.
3. **Unknown injury:** the count tests with all 28 counted as injured, then as not injured.
4. **Power for null results:** smallest detectable difference (80% power, alpha 0.05) for the tests that find nothing (expected: speed).

## Step 7. Reading the strength
- Odds ratio: about 1.7 small, 3.5 medium, 6.7 large (Chen et al., 2010).
- phi and Cramér's V: 0.1 small, 0.3 medium, 0.5 large; with a 10% injury share phi stays small, so it is read with the odds ratio.
- Gamma: 0.1 weak, 0.3 moderate, 0.5 strong; Somers' d is smaller (it counts ties).
- Hedges' g: 0.2 small, 0.5 medium, 0.8 large; eta^2: 0.01 small, 0.06 medium, 0.14 large.

## Step 8. Write-up
For each question: Observation, Statistical evidence, Conclusion, and **one guideline sentence** such as "Crashes with a vulnerable road user involve an injury significantly more often than crashes with light vehicles (Fisher's exact test, Holm p < 0.0001)". Notebook `07`, `docs/conclusions/step_d_confirmatory.md` rewritten; the report gets one table of the 14 tests, the assumption summary, the strength measures, and one paragraph each on confounding / Simpson's paradox and on the replication.

## Status (6 December)
Done: 5a, 5a2, 5b, 5c (CMH, clustered errors, archive, robustness, power), 5d (figure). Results in [step_d_confirmatory.md](../conclusions/step_d_confirmatory.md). Deviations from this plan: the ADS trend was dropped (Holm over 14 tests); parking lot used chi-square (expected counts fine); the archive tests use the records where each test's own variables are known; clustered standard errors are only a check (19 unequal clusters); night is reported as exploratory (default, to confirm).

## Open for the student
- Are these the right 5? (Alternatives: swap Q4 for the operator-within-company question, or drop night from Q3.)
- Night: keep it in the main family (the replication is the real check), or exploratory only?
- Company groups for the strata: Waymo / other (more stable, my default) or Waymo / Zoox / other?
