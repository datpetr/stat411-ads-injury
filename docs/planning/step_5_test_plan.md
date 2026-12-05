# Step 5: confirmatory test plan (on the imputed data)

Written 5 December 2026, before any test is run, for the student to review. Replaces
[step_d_test_plan.md](step_d_test_plan.md) (2-3 Dec, data before the gaps and the new EDA);
the student's rules below are unchanged. Planned code: `src/step5a_assumptions.py`,
`src/step5b_tests.py`, `src/step5c_checks.py`; notebook `07_step5_confirmatory.ipynb`.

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
| chi-square omnibus | D2 rule (Li, Meng, Raghunathan and Rubin, 1991): combines the 20 chi-square values into one F test |
| Fisher's exact and permutation p-values | median p over the 20 sets (Eekhout et al., 2017) |

- Assumption checks are made on imputed set 1 and repeated on the known values only.
- Complete records only (773) are a check, not the main result.

## Step 1. Hypotheses (from the EDA conclusions)
| # | Question (EDA source) | H0 |
|---|---|---|
| Q1 | Does the injury share differ between crash partners? (C2: V 0.24) | same share in all 5 partner groups |
| Q2 | Do more contact areas go with more injuries? (C2: gamma 0.46 ADS, 0.11 partner) | same share for 2+ and 0-1 areas; no trend over 0, 1, 2+ |
| Q3 | Within a company, is an operator present linked to injury? (C3: crude 1.44, within company 1.98) | common odds ratio = 1 across companies |
| Q4 | Do injured crashes involve older vehicles? (C2: logistic p = 0.0002; C3: weaker within Waymo) | same mean model year |
| Q5 | Are parking lots safer, and is night riskier? (C2: road p = 0.032, parking OR 0.06; night 14.6% vs 9.0%) | same share across road groups; same share night and day |
| Q6 | Is the ADS speed linked to injury? (C2: r 0.00) | same mean speed |
| Q7 | Do weather, movement and company show no link? (C2: p 0.34, 0.44, 0.70; drop candidates) | same share across levels |

Groups fixed now, before testing: road (street, intersection, parking lot, other); company (Waymo, Zoox, other) for strata, (Waymo, other) where cells are small; movement (stopped, proceeding straight, parked, other); weather (clear, cloudy, partly cloudy, other); night = 21 to 2 h.

## Step 2. Assumption checks (`step5a`)
| Check | How | Rule |
|---|---|---|
| Independence | one record per vehicle; identical rows (479 over the 13 columns) looked at again | records kept as independent; noted as a limitation |
| Expected counts 2 x 2 | expected table | all cells at least 5, else Fisher's exact test |
| Expected counts, larger table | same | Cochran (none below 1, at most 20% below 5), else permutation p (10,000 shuffles) |
| Normality (Q4, Q6) | Shapiro-Wilk and Q-Q plot per injury group; log / Yeo-Johnson tried | if not met: large-sample rule |
| Large-sample rule | n > 25 x skewness^2 in each group | if met, the t-test on means is valid |
| Equal variances | Levene (median) and SD ratio | Welch if unequal or groups very unequal in size |
| Same odds ratio across strata (Q2, Q3) | Breslow-Day | if rejected: no pooled MH odds ratio; report by stratum |

## Step 3. Tests (`step5b`)
| # | Test | Why | Strength |
|---|---|---|---|
| Q1 omnibus | chi-square 5 x 2, df 4 (D2 pooled) | Cochran expected to hold | Cramér's V |
| Q1 follow-up | each partner against light vehicle (4 tests): chi-square or Fisher by expected counts; plus adjusted residuals of all 5 groups (Bonferroni cut-off 2.58) | omnibus first | OR (95% CI), phi |
| Q2a | ADS contact 2+ against 0-1: chi-square | expected counts | OR, phi |
| Q2b | partner contact 2+ against 0-1: chi-square; by partner (light vehicle / other) if Breslow-Day rejects (C3: 4.05 vs 29.4) | interaction found in C3 | OR, phi |
| Q2c | Cochran-Armitage trend over 0, 1, 2+ for ADS and partner contact areas | ordinal; does not depend on the 2+ cut-off | gamma, Somers' d |
| Q3 | Cochran-Mantel-Haenszel test, operator x injury by company (Waymo / other); crude test as a check | company is a confounder (C3) | MH odds ratio; crude OR; Breslow-Day; also by partner (C3 interaction) |
| Q4 | Welch t-test, mean model year injured vs not; blocked check: linear model with company as block (robust HC3 errors) | large-sample rule; unequal SDs | difference in means (95% CI), Hedges' g |
| Q5a omnibus | chi-square 4 road groups x 2 | Cochran | Cramér's V |
| Q5a follow-up | parking lot against other roads: Fisher (few injuries) | only if the omnibus is significant | OR, phi |
| Q5b | night against day: chi-square; CMH by company as a check | band chosen after the EDA, so also replicated (Step 6) | OR, phi |
| Q6 | Welch t-test, mean speed injured vs not; bootstrap of the difference (10,000) as a check; blocked by movement (stopped / moving) | skew 2.4; large-sample rule to check | difference in means, Hedges' g |
| Q7 | chi-square omnibus for weather (4 groups), movement (4), company (3) | Cochran | Cramér's V |

A randomized block design or a Latin square cannot be used: the data are observational and injury is an outcome, not an assigned treatment. Blocking is done in the analysis (block factor, CMH strata).

## Step 4. Multiple testing
Holm over the 19 main tests: Q1 omnibus and 4 follow-ups, Q2a, Q2b, two Q2c trends, Q3, Q4, Q5a omnibus and follow-up, Q5b, Q6, three Q7 tests. Assumption checks, adjusted residuals, Breslow-Day, blocked and Simpson's tables are checks, not in the family.

## Step 5. Simpson's paradox and interactions (`step5c`)
| Result | Strata |
|---|---|
| vulnerable road user | company; year |
| parking lot | company; partner (light / other) |
| ADS 2+, partner 2+ | company; partner |
| operator | company (main test); partner |
| night | company; partner |
| model year, speed | crude against blocked difference |
For each: crude OR, stratum ORs, MH OR, Breslow-Day. Reading: reversal of direction in strata with enough data = Simpson's paradox; crude and MH OR more than 10% apart = confounding; Breslow-Day p < 0.05 = the size depends on the stratum (report by stratum). Strata with fewer than 5 injuries shown, not read.

**Adjusted check:** the pooled logistic model of step 4d (all predictors together) shows whether each link holds when the others are held fixed.

## Step 6. Robustness and replication (`step5c`)
1. **Archive replication:** the hypotheses come from the EDA of the same data, so their p-values are too optimistic, most of all for night (band chosen after looking). The archive file (1,466 crashes with known injury, 2021-2025, no crash in both files) repeats the 19 tests with its own Holm family, on its complete records. A result replicates if it has the same direction and Holm p < 0.05.
2. **Complete records only:** the 19 tests on the 773 complete records.
3. **Unknown injury:** the count tests with all 28 counted as injured, then as not injured.
4. **Power for null results:** smallest detectable difference (80% power, alpha 0.05) for the tests that find nothing (expected: speed, Q7).

## Step 7. Reading the strength
- Odds ratio: about 1.7 small, 3.5 medium, 6.7 large (Chen et al., 2010).
- phi and Cramér's V: 0.1 small, 0.3 medium, 0.5 large; with a 10% injury share phi stays small, so it is read with the odds ratio.
- Gamma: 0.1 weak, 0.3 moderate, 0.5 strong; Somers' d is smaller (it counts ties).
- Hedges' g: 0.2 small, 0.5 medium, 0.8 large.

## Step 8. Write-up
For each question: Observation, Statistical evidence, Conclusion (notebook `07`, `docs/conclusions/step_d_confirmatory.md` rewritten); the report gets the main table, the assumption summary, the strength measures, and one paragraph each on blocking / Simpson's paradox and on the replication.

## Open for the student
- Is the list of questions right? (Q7 tests the drop candidates, so that dropping them later has evidence.)
- Night: keep it in the main family (with the replication as the real check), or only as an exploratory result?
- Company groups for strata: Waymo / other (more stable) or Waymo / Zoox / other?
