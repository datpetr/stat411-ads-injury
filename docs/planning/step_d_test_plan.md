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
The archive replication (7.3) repeats the 12 tests with its own Holm family; the
sensitivity reruns (7.2, 7.4) apply Holm over their 12 or 9 tests the same way.

## Step 6. Reading the strength

- Odds ratio: about 1.7 small, 3.5 medium, 6.7 large (Chen et al., 2010, for a rare
  outcome).
- phi and Cramér's V: 0.1 small, 0.3 medium, 0.5 large (Cohen). With a 10% injury share
  phi cannot get near 1, so it understates the link; read it with the odds ratio.
- Gamma: about 0.1 weak, 0.3 moderate, 0.5 strong; it ignores ties, so it is larger than
  Somers' d, which is also given.

## Step 7. Robustness, follow-ups and replication (added after the first run)

Added on 3 December 2026 after a review of Steps 1 to 6 found gaps. The 12 main tests and
their Holm family do not change; everything below is a check, except the archive
replication, which has its own Holm family. Code: `src/11_robustness.py` (items 7.1, 7.2,
7.4 to 7.7) and `src/12_replication.py` (item 7.3); tables `reports/tables/11_*.csv`,
`12_*.csv`.

### 7.1 Speed and movement contradictions (promised in the report)
- **What:** 16 records whose speed contradicts the movement (11 "Stopped" with speed above
  0, 5 "Proceeding Straight" with speed 0), listed in `reports/tables/02_flagged_rows.csv`.
- **How:** rerun Q4 (speed 0 against moving) and the moving-speed part of Q5 without them.
- **Reading:** the result holds if the conclusion (significant or not after the same Holm
  threshold) and the direction stay the same.

### 7.2 Records where a person may have been driving
- **What:** 51 records with Engagement Status "Verified Not Engaged" in the raw current file.
- **How:** rerun all 12 main tests without them, with Holm over the 12.
- **Reading:** as in 7.1, for every test; report the largest change in an odds ratio or a
  difference in means.

### 7.3 Replication on the archive file
- **Why:** the hypotheses came from the exploratory analysis of the same data, so the
  p-values of the main tests are too optimistic. The archive file holds other crashes
  (2021 to 2025; no crash found in both files, see `docs/cross_file_duplicates.md`).
- **Data:** `data/processed/sgo_ads_clean_archive.csv`, 1,466 records with known injury,
  140 injuries. The same cleaning and the same variable definitions as the current file
  (`src/01_build_clean.py --source archive`). Levels checked before the run (no test
  computed): the archive has the same 5 crash partners and the road levels Street 842,
  Intersection 463, Parking Lot 102, Highway / Freeway 53, Traffic Circle 4, missing 2; no
  level that the current file lacks, so the same 4 road groups are used.
- **How:** the same 12 tests, with the same assumption checks (expected counts decide
  chi-square or Fisher; the large-sample rule and Welch for the means), Holm over the 12.
  Then, for each 2 x 2 test, the odds ratios of the two files are compared with Breslow-Day,
  using the file as the stratum.
- **Reading:** a result replicates if it has the same direction and Holm p < 0.05 in the
  archive. Breslow-Day p < 0.05 means the size differs between the files. Caveat: the
  archive was reported under the first and second amended orders, which required more
  property-damage crashes, so the injury share and some sizes can differ; the direction is
  the main check.

### 7.4 Unknown injury status (28 records)
- **What:** the 28 records left out because injury is unknown. They are more common for
  vulnerable road users and for Zoox (step B).
- **How:** two extreme cases: all 28 counted as injuries, then all 28 as no injury. Rerun
  the 9 count tests (Q1 to Q4) in both cases.
- **Reading:** a result is robust if it keeps its direction and Holm significance in both
  cases; report the range of the odds ratios.

### 7.5 Follow-up of the omnibus tests: adjusted residuals
- **What:** Q1 (5 crash partners) and Q2 (4 road groups); so far only one group of each was
  followed up.
- **How:** adjusted standardized residual of the injury cell of every group (observed minus
  expected, divided by its standard error; normal under H0). Bonferroni cut-off over the
  groups: 2.58 for 5 groups (alpha 0.05 / 5), 2.50 for 4 groups (0.05 / 4).
- **Reading:** a residual above the cut-off means more injuries than expected in that
  group, below minus the cut-off means fewer.

### 7.6 Trend test for contact areas (ordinal)
- **What:** the number of contact areas is ordered; the main tests split it at 2+, a
  cut-off taken from the exploratory analysis.
- **How:** Cochran-Armitage trend test over 0, 1, 2+ areas (scores 0, 1, 2), for ADS and
  partner contact areas, all records and light vehicles. Expected counts as in Step 2.
- **Reading:** if the trend test agrees with the split test, the result does not depend on
  the cut-off. The main family stays as approved; the trend tests are checks.

### 7.7 Power of the tests that found nothing
- **What:** Q4 and Q5 are not significant; "not significant" only means no evidence.
- **How:** smallest difference the test could detect with 80% power at alpha 0.05
  (two-sided), from the group sizes and standard deviations: about 2.8 x the standard error
  of the difference for Welch t (model year, hour, moving speed); smallest detectable odds
  ratio for speed 0 against moving (two proportions). Alpha 0.05 is the most generous case;
  after Holm the detectable differences are larger.
- **Reading:** if the detectable difference is large compared with a meaningful one, the
  result is "no evidence, but differences of that size cannot be ruled out".

### 7.8 Interactions: does any result change size or flip direction in a subgroup?
Added on 3 December 2026 at the student's request. Code: `src/13_interactions.py`; tables
`reports/tables/13_*.csv`.
- **What:** the 6 significant 2 x 2 results (vulnerable road user; parking; 2+ ADS and 2+
  partner contact areas, all records and light vehicles). The two omnibus results are
  covered through their follow-ups.
- **Strata:** each of company (Waymo, other), crash partner (5 groups), road group (4),
  stopped or moving, and year of the crash (2025, 2026), except the variable that defines
  the result (for example, no crash-partner strata for vulnerable road users).
- **How:** for every result and stratifier: odds ratio with Woolf 95% interval in each
  stratum; Breslow-Day test (do the odds ratios differ in size?); Gail-Simon test (do they
  differ in direction, a crossover?). Strata with fewer than 5 injuries, or with an empty
  row, are shown but left out of the tests. Holm over all Breslow-Day p-values, and
  separately over all Gail-Simon p-values.
- **Blocked means (Step 3):** the block analysis assumes the injury difference is the same
  in every block. Test the injury x block interaction (robust HC3 Wald test) for model year
  x company and moving speed x road type, using the blocks with at least 2 records in each
  injury group.
- **Reading:** Gail-Simon Holm p < 0.05, or a stratum whose interval excludes 1 on the other
  side, is a flip: the report must say where the result does not hold. Breslow-Day Holm
  p < 0.05 without a flip: the size differs, the direction holds. A significant interaction
  in a block model: report the difference by block, not the average. Many strata are small,
  so "no flip found" means "no evidence of one"; stratum sizes are reported.

## Step 8. Write-up

For each question: Observation, Statistical evidence, Conclusion (notebook and
`docs/conclusions/step_d_confirmatory.md`); the report gets the main table, the
assumption summary, the strength measures and one paragraph on blocking and Simpson's
paradox. Step 7 goes into the notebook (new parts) and the conclusion; the report gets one
short paragraph (replication result first) and, if space allows, the archive column in
Table VII.
