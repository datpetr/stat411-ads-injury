# Step D: test plan

Written before the final run, for the student to review. Code: `src/07_assumptions.py`
(checks), `src/08_confirmatory.py` (tests), and a new Simpson's paradox check.

## Rules set by the student

1. **Order of tests:** a parametric test if its assumptions hold; otherwise resampling
   (bootstrap, permutation); a non-parametric rank test only if nothing else works.
2. **Several groups:** an omnibus test first (ANOVA, or chi-square for counts), then
   follow-ups, because testing pairs one by one raises the alpha error. Use blocking to
   reduce variance where possible.
3. **Strength, not only p:** every count test gets an odds ratio and a measure that fits
   the scale (nominal: phi, Cramér's V; ordinal: gamma, Somers' d).
4. **Variances:** check equal variances before any t-test.
5. **Simpson's paradox:** check whether a link changes or reverses within subgroups.
6. **Plan first:** this file.

## Step 1. Hypotheses

All come from the exploratory analysis (step C) on the same data, so the follow-ups are
treated as tests after the omnibus test, not as independent planned tests.

| # | Question | H0 |
|---|---|---|
| Q1 | Does the injury share differ between crash partners? | same share in all 5 groups |
| Q2 | Does it differ between road types? | same share in all road groups |
| Q3 | Do 2+ contact areas go with more injuries? | same share for 2+ and 0-1 areas |
| Q4 | Do stopped and moving vehicles differ? | same share |
| Q5 | Do injury and no-injury crashes differ in mean model year, hour, moving speed? | same mean |

## Step 2. Assumption checks (`07_assumptions.py`)

| Check | How | Rule |
|---|---|---|
| Independence | repeated incident IDs | none repeated: met |
| Expected counts, 2 x 2 | `chi2_contingency` expected table | all cells at least 5, else Fisher's exact test |
| Expected counts, larger table | same | Cochran: none below 1 and at most 20% below 5, else resampled p |
| Normality | Shapiro-Wilk and Q-Q plot per group | if not met: large-sample rule |
| Large-sample rule (CLT) | n > 25 x skew^2 in each group | if met: t-test on the means is valid |
| Equal variances | Levene (median-centred) and the ratio of the SDs | decides Student or Welch |
| Same odds ratio across strata | Breslow-Day | if not met: no pooled Mantel-Haenszel; test within strata |

Results already known: Fisher needed only for vulnerable road users (4.5 expected);
normality fails everywhere but the large-sample rule holds (model year only just: 178
against 167 needed); Levene rejects only for hour, but model year has SD 1.44 against 1.08
with a group 8.6 times bigger, which Levene misses (few distinct values). Breslow-Day
fails for partner contact areas.

## Step 3. Tests

| # | Test | Why this test | Strength measures |
|---|---|---|---|
| Q1 omnibus | chi-square, 5 x 2, df 4 | Cochran met | Cramér's V |
| Q1 follow-up | vulnerable road user against others: Fisher's exact test | 4.5 expected | OR (Woolf 95% CI), phi |
| Q2 omnibus | chi-square, 4 road groups x 2, df 3 | Cochran met (1 of 8 cells below 5, 4.2) | Cramér's V |
| Q2 follow-up | parking against other roads: chi-square, df 1; only if the omnibus test is significant | expected counts met | OR, phi |
| Q3 | 2+ against 0-1 contact areas: chi-square, df 1; all records and within light vehicles (Breslow-Day fails) | expected counts met | OR, phi; gamma and Somers' d over 0, 1, 2+ (ordinal) |
| Q4 | speed 0 against moving: chi-square, df 1 | expected counts met | OR, phi |
| Q5 | Welch t-test for each of model year, hour, moving speed | large-sample rule met; Welch for all three, because unequal variances and very unequal groups make Student's t reject too often, and Levene misses it for model year | difference in means, 95% CI |

**Road groups for Q2** (fixed by meaning before testing): parking (lot and garage),
street and other (street, traffic circle, unpaved road), intersection, highway. The 7
original levels are tested as a sensitivity check, with a resampled p-value (Cochran not
met: levels of 5, 4 and 1 records).

**Checks for Q5** (not in the Holm family): Levene and Student's t for comparison;
bootstrap of the difference in means (10,000 resamples, seed 411); studentized
permutation test (10,000 shuffles, Welch t); skew of the bootstrap differences (near 0
supports the large-sample rule).

**Blocking for Q5:** a block factor in a linear model with robust (HC3) errors, which is
the analysis side of a randomized block design. Company for model year (explains 19% of
its variance), road type for moving speed (30%); no useful block for hour. A randomized
block design or a Latin square cannot be used as a design: the data are observational and
injury is an outcome, not an assigned treatment. Model year and moving speed compare only
two groups, so a one-way ANOVA equals the t-test (F = t^2).

## Step 4. Simpson's paradox check (new)

For each association, the crude odds ratio is compared with the odds ratios inside strata
of a likely confounder, plus the Mantel-Haenszel (pooled) odds ratio and Breslow-Day.

| Association | Strata |
|---|---|
| Vulnerable road user | company (Waymo, other) |
| Parking | company; crash partner |
| 2+ contact areas | company (crash partner already held fixed) |
| Speed 0 against moving | company; crash partner |
| Model year, moving speed | crude against blocked difference (Step 3) |

Reading: a reversal of direction in the strata, with enough data, is Simpson's paradox; a
change of more than 10% between crude and pooled OR means confounding; Breslow-Day p <
0.05 means the link differs between strata (report by stratum). Strata with fewer than 5
injuries are shown but not interpreted. These are checks, not in the Holm family.

## Step 5. Multiple testing

Holm over the 12 main tests: Q1 omnibus and follow-up, Q2 omnibus and follow-up, four Q3
tests, Q4, three Q5 tests. Checks, blocking and Simpson's tables are not in the family.

## Step 6. Reading the strength

- Odds ratio: about 1.7 small, 3.5 medium, 6.7 large (Chen et al., 2010, for a rare
  outcome).
- phi and Cramér's V: 0.1 small, 0.3 medium, 0.5 large (Cohen). With a 10% injury share
  phi cannot get near 1, so it understates the link; read it with the odds ratio.
- Gamma: about 0.1 weak, 0.3 moderate, 0.5 strong; it ignores ties, so it is larger than
  Somers' d, which is also given.

## Step 7. Write-up

For each question: Observation, Statistical evidence, Conclusion (notebook and
`docs/conclusions/step_d_confirmatory.md`); the report gets the main table, the
assumption summary, the strength measures and one paragraph on blocking and Simpson's
paradox.
