# Step 3: EDA plan (for the student to order)

Written 5 December 2026, after the tidy step was applied (commit `3044daa`). Nothing here
has been run yet as part of step 3. The student chooses the order and the parts; each part is
then run, shown and discussed before the next.

Data: `data/processed/sgo_ads_clean_current.csv`, 1,744 records (one ADS vehicle in one
crash), 16 columns. Unknown injury (28) is left out only where the outcome is needed (1,716).

## 1. Data section: all variables

| # | Column | Role | Type | Values (count) | Missing | Notes |
|---|---|---|---|---|---|---|
| 1 | `report_id` | ID | - | 1,744 unique | 0 | never a predictor |
| 2 | `injury` | **outcome** | binary | no 1,538, yes 178 (10.4%) | 28 | any involved person, confirmed or claimed; imbalanced |
| 3 | `crash_with` | predictor | nominal, 5 levels | light vehicle 1,205, heavy vehicle 222, other/unknown 144, fixed object/animal 126, vulnerable road user 47 | 0 | NHTSA "Crash With", grouped in cleaning |
| 4 | `roadway_type` | predictor | nominal, 7 levels | street 1,200, intersection 343, parking lot 146, highway/freeway 44, parking garage 5, traffic circle 4, unpaved road 1 | 1 | 3 rare levels (< 10) |
| 5 | `sv_movement` | predictor | nominal, 14 levels | stopped 751, proceeding straight 603, parked 132, left turn 77, right turn 48, changing lanes 40, backing 27, passing 25, other 13, lane/road departure 11, parking maneuver 8, entering traffic 4, merging 3, U-turn 1 | 1 | "prior to" the crash; 6 levels below 15 |
| 6 | `reporting_entity` (company) | predictor / confounder | nominal, 20 levels | waymo 1,441 (83%), zoox 93, avride 89, tesla 43, may mobility 21, motional 15, 14 others | 0 | one company dominates |
| 7 | `weather` | predictor | ordinal-like, 5 levels | clear 1,272, cloudy 237, partly cloudy 171, rain 61, other adverse 3 | 0 | most severe ticked condition |
| 8 | `operator_present` | predictor | binary | no 1,463, yes 281 | 0 | safety driver or remote operator |
| 9 | `within_odd` | **to decide** | binary | yes 1,727, no 2 | 15 | 15 hidden by the company (Nuro); almost constant |
| 10 | `speed_mph` | predictor | numeric (discrete) | 0 to 65, median 0; 893 zeros (51%) | 0 | "at the time of" the crash; skew 2.45 |
| 11 | `model_year` | predictor | numeric | 2017 to 2027, median 2024 | 0 | skew -2.13; 1,355 are 2024 |
| 12 | `hour` | predictor | numeric, circular | 0 to 23, median 13 | 0 | 23 h is next to 0 h |
| 13 | `inc_month` | **to decide** | numeric, circular | 1 to 12 | 0 | Jan-Mar only 2026, Nov-Dec only 2025 |
| 14 | `n_sv_contact` | predictor | count | 1 to 6, median 1 | 10 | skew 6.35; 1,640 are 1 |
| 15 | `n_cp_contact` | predictor | count | 0 to 3, median 1; 154 zeros | 119 | 0 = partner has no vehicle body; 111 of the missing have partner "other/unknown" |
| 16 | `inc_year` | helper | 2 levels | 2025 572, 2026 1,172 | 0 | for vehicle age and as a stratum; not a predictor |

Count: 1 outcome, 11 candidate predictors (5 nominal: partner, road, movement, company,
weather; 1 binary: operator; 3 numeric: speed, model year, hour; 2 counts: contact areas),
2 to decide, 1 ID, 1 helper. Real missing predictor values: 146 cells (0.6% of 13 x 1,744).

## 2. What EDA is usual for a binary outcome (following guideline part C)

Guideline C: EDA comes **before imputation, to understand the missingness mechanism**;
univariate; bivariate/multivariate (correlation matrices and scatter plots for continuous
variables; chi-square, odds ratios, Cramér's V for categorical ones); high-quality plots
(mosaic, box plots with jitter, interactive if possible).

The outcome is binary, so "related to the target" means: **does the injury share change
across the levels of a category, or along a number?** Correlation with a 0/1 outcome says
little; injury rates, odds ratios and plots of the rate do the work.

### C1. Univariate (one variable at a time)

| Variable type | Usual tools | What we look for | Our variables |
|---|---|---|---|
| Binary outcome | counts, share with 95% interval | imbalance (minority share) | injury: 10.4% yes |
| Categorical | frequency table, bar chart | rare levels, one dominant level, almost constant | partner, road, movement, company, weather, operator, Within ODD |
| Numeric / count | mean, sd, median, quartiles, min-max, skewness, zero share; histogram, box plot, Q-Q plot | shape (skew, many zeros, several peaks), outliers (IQR rule), impossible values | speed, model year, hour, month, two contact counts |

### C2. Bivariate: each predictor against injury

| Predictor type | Usual tools | What we look for |
|---|---|---|
| Categorical | 2 x k table, injury rate per level with Wilson interval, chi-square (Fisher or permutation if expected counts < 5), Cramér's V (phi for 2 x 2), odds ratio with 95% interval against a reference level; mosaic plot | which levels have a higher or lower injury share, and how strong the link is |
| Ordered categorical or count (weather severity, contact areas) | same, plus gamma or Somers' d | a trend: more areas, more injuries? |
| Numeric | box plot with jitter by injury; summaries by injury; injury rate per band (with interval); **empirical logit plot** (log-odds of injury per band against the band's mean) | a difference in level or spread; whether the link is straight on the log-odds scale (needed by logistic regression in step 7) |

### C3. Bivariate/multivariate: predictors against each other

| Pair type | Usual tools | Why |
|---|---|---|
| Numeric - numeric | correlation matrix (Pearson and Spearman, Spearman for skewed data), scatter plots with jitter (discrete values) | redundancy, collinearity |
| Categorical - categorical | Cramér's V matrix, cross tables, mosaic plot | redundancy (e.g. company and operator) |
| Numeric - categorical | box plots by group, correlation ratio (eta) | e.g. speed by movement, contact areas by partner |
| Three-way (multivariate) | injury rate of one predictor **within** levels of another (company, year, partner) | confounding, interaction, Simpson's paradox |

### C4. Missingness (why EDA comes before imputation)

| Usual tools | What it tells |
|---|---|
| missing count and percent per variable; per record | how much and where |
| missingness pattern matrix / heat map; which gaps occur together | one cause behind several gaps? |
| missing indicator (1 = missing) against every observed variable: rates by category (chi-square, Cramér's V), box plots of numbers by missing / not missing | if missingness depends on observed variables: **not MCAR, possibly MAR** |
| missing indicator against injury | whether dropping incomplete rows would bias the outcome |

Little's test and the MCAR/MAR/MNAR decision follow in step 4, from this evidence.

### C5. Visualization

Mosaic plots (partner x injury), box plots with jitter (speed, hour by injury), bar charts
of injury rate with intervals, correlation heat maps, missingness heat map. Interactive:
an HTML version of the main plots (plotly) if wanted; static PDF/PNG for the report.

## 3. Questions for the student before starting

1. **Order** of C1 to C5 (suggestion: C1 -> C4 -> C2 -> C3, with plots C5 made inside each).
   Missingness early, because the guideline puts it at the centre of the EDA.
2. **Gaps:** the guideline says EDA before imputation *to understand the missingness
   mechanism*. If the created 5-10% gaps should be part of what the EDA studies, step 2b
   comes first; otherwise the EDA sees only the 146 real gaps.
3. **Rare levels:** threshold for "rare" in C1 (suggestion: fewer than 30 records).
4. **Within ODD and month:** decided after C1 and C2.
5. **Interactive plots:** yes (HTML files next to the notebook) or static only.

## Results so far

Order chosen by the student (5 Dec): gaps first (step 2b), then C1.

**C1 (done 5 Dec, `src/eda_c1_univariate.py` on the gaps file; tables `c1_*.csv`).** Rare =
fewer than 30 records. Figures in `reports/figures/c1_univariate/` (student: a subfolder per
step; later steps get their own folder, and the old flat figures move when their step is
rerun, since the report still points to them). One per variable in `variables/<column>` (student: no grouped
panels, every level shown, no "others" bar). Categorical: all levels with counts and
shares (of all 1,744 records). Standard univariate choices: speed, hour, month (real
spread): histogram without numbers on the bars (student: too crowded; speed: 0 alone, then
5 mph bins), Tukey box plot
(horizontal like the histogram; dots = values beyond 1.5 IQR; median, Q1, Q3, min, max and
the number of dots in a corner note), normal Q-Q plot. A violin plot was tried and dropped
(student: the histogram already shows the shape). Model year and the contact counts (few
whole-number values, IQR 0): one bar per value instead, since a box plot collapses to a
line. No jitter in C1 (student: it shows nothing for one variable); jitter is for C2/C3,
where a binary or whole-number axis makes points fall on each other.
Overview figures (student: grouped by meaning, categorical and numeric scales kept apart):
in `overview/`: `cat_crash` (injury, crash partner, road type, movement, weather), `cat_vehicle`
(company, operator present, Within ODD), `num_time` (hour, month: histogram + violin),
`num_crash_vehicle` (speed: histogram + violin; ADS and partner contact areas, model
year: one bar per value). The per-variable figures stay for detail.
Rerun after the gaps were changed to "7% per predictor" (each predictor 122 missing).
- Injury: 178 of 1,716 (10.4%, 95% CI 9.0 to 11.9%); 8.6 no per yes; 28 unknown.
- Rare levels: road type 3 (10 records: garage, traffic circle, unpaved), movement 8 (78),
  company 15 of 19 visible (73; one 1-record company is hidden by a gap), weather 1 (other
  adverse, 3), Within ODD 1 ("no", 2).
- Dominant levels: Within ODD yes 99.9%, operator no 84.0%, Waymo 82.7%, weather clear 72.6%.
- Speed: 51% zeros, skew 2.45, long right tail (max 65); model year: 77% are 2024, IQR = 0;
  hour: two peaks (night 0-2 h, afternoon), low at 3-5 h, wraps around midnight; month:
  roughly flat, peak in September; contact counts: almost all 1.
- The IQR rule flags 370 model years and 89/196 contact counts only because the IQR is 0
  (q1 = q3); they are real values, not outliers.

**C2 (done 5 Dec, `src/eda_c2_vs_injury.py`; tables `c2_*.csv`; figures in
`reports/figures/c2_vs_injury/`).** Known values of each pair (injury known: 1,716, 10.4%).
p-value: chi-square if Cochran's rule holds, otherwise permutation; Fisher for 2 levels.
Figures (student: bars with interval lines were confusing): 100% share bars per level (a
mosaic with equal widths) and an odds-ratio forest plot against the most common level (levels
with 20+ records); numbers: box plot with jitter (model year: grouped bars), jittered 0/1
scatter with a logistic fit and observed band rates, empirical logit. Overviews: share bars by
group, all odds ratios, numbers, mosaic of crash partner, and an association matrix of all 14
variables (Cramér's V; eta; |Spearman|; student's request).

| Variable | Test | Strength | Main odds ratios (95% CI) |
|---|---|---|---|
| Crash partner | p < 0.001 | V 0.24 | vulnerable road user 6.86 (3.62-12.98); heavy vehicle 0.25; other/unknown 0.06 |
| Road type | p = 0.032 (perm.) | V 0.10 | parking lot 0.06 (0.01-0.42) |
| Movement | p = 0.44 | V 0.09 | none clear |
| Company | p = 0.70 | V 0.09 | none clear |
| Operator present | Fisher p = 0.090 | V 0.04 | yes 1.44 (0.96-2.15) |
| Within ODD | Fisher p = 1.0 | V 0.01 | only 2 "no" |
| Weather | p = 0.34 | gamma -0.10 | partly cloudy 0.49 (0.24-0.99) |
| ADS contact areas | p = 0.0003 | gamma 0.46 | 2 areas 2.29 (1.25-4.21) |
| Partner contact areas | p = 0.0001 | gamma 0.11 | 0 areas 1.79; 2 areas 3.89 (1.94-7.80) |
| Speed | logistic p = 0.93 | r 0.00 | flat, not linear in log-odds |
| Hour | | r 0.03 | higher at night (0-2 h, 21-23 h); circular |
| Month | | r 0.02 | flat |
| Model year | logistic p = 0.0002 | r -0.09, gamma -0.24 | older vehicles more injuries (<= 2021: 19%) |

Strong links between predictors (for C3): company - operator 0.78, partner - partner contact
areas 0.73, movement - speed 0.63, road - speed 0.51, company - model year 0.41, company -
ADS contact 0.42. The model-year effect may come from the company.
Decision (student, 5 Dec): Within ODD and month dropped from the build and all later steps.
C3 next.

Notes for later (student, 5 Dec):
- **Join rare levels into groups during the analysis** (not in the EDA, which shows every
  level): road type (garage, traffic circle, unpaved: 10 records), movement (8 levels below
  30 records, 78 records), company (15 companies below 30; e.g. Waymo / Zoox / other), weather
  (other adverse: 3), contact counts (3+ areas). Decide per step (tests, model) and keep the
  grouping the same afterwards.
- **Candidates to drop later, weak link with injury in C2** (association with injury in the
  C2 matrix): speed 0.00, hour 0.03, operator present 0.04 (Fisher p = 0.09), weather 0.05
  (p = 0.34), movement 0.09 (p = 0.44), company 0.09 (p = 0.70). Not dropped now: a weak
  crude link can hide a link inside strata (C3, Simpson's paradox) or in the model with other
  predictors; decide after C3 and the feature selection (step 6).

**C3 (done 5 Dec, `src/eda_c3_predictors.py` on the gaps file after the drop; tables
`c3_*.csv`; figures in `reports/figures/c3_predictors/`).** Known values of each pair.
- Numbers: all correlations weak (largest Spearman: speed - partner contact -0.25, ADS -
  partner contact 0.20). No redundant numeric pair.
- Categories (Cramér's V): company - operator present 0.78 (Waymo 95% without operator;
  Avride, May, Motional, Nuro, Aurora always with one; Zoox 35%, Tesla 16%). All other pairs
  0.07-0.32.
- Category - number (eta): partner - partner contact areas 0.73 (fixed object: always 0;
  vulnerable road user: 64% 0), movement - speed 0.63 (stopped/parked = 0 mph), road - speed
  0.51 (highway median 54 mph), company - model year 0.41 (Tesla all 2026+, Zoox 31% <= 2021),
  company - ADS contact 0.42.
- Strata (crude odds ratio vs within company / year / partner, Mantel-Haenszel, Breslow-Day):
  no direction changes, so **no Simpson's paradox**. Vulnerable road user (MH 7.3 by company,
  6.8 by year), parking lot (0.09), model year <= 2023 (1.86 by company; not only a company
  effect, though it weakens within Waymo: 1.41, CI 0.65-3.03), contact areas stay.
  Changes: **operator present** rises within company (crude 1.44, 0.96-2.15 -> MH 1.98,
  1.12-3.49; Waymo 2.41): company hid the effect (confounding). **Interactions with the
  partner** (Breslow-Day p < 0.05): operator present (light vehicle 0.93, other partners 4.71),
  ADS contact areas 2+ (light vehicle 4.45, other 0.44), partner contact areas 2+ (4.05 vs
  29.4). Candidates for interaction terms in step 7.
- Collinearity (GVIF^(1/(2df)), draft set with rare levels grouped, 784 complete records):
  all below 2.2 (largest: partner contact areas 2.01, operator 1.64). No predictor must go for
  collinearity; partner and partner contact areas overlap most.

**C4 (done 5 Dec, `src/eda_c4_missingness.py` on the gaps file and the mask; tables `c4_*.csv`;
figures in `reports/figures/c4_missingness/`).** Real and created gaps kept apart.
- Amount: every predictor 122 missing (7.0%); real gaps only in partner contact areas (119),
  ADS contact areas (10), road (1), movement (1); injury 28. Per record: 784 complete (45%),
  659 one gap, 230 two, 61 three, 10 four. 773 complete records with known injury.
- Pattern: gaps do not occur together (largest phi between missing flags 0.06).
- Gap against observed values: 13 of 132 tests at p < 0.05 (6.6 expected). 7 are the real
  gaps of partner contact areas: crash partner (V 0.82; 101 of 131 "other/unknown" partners
  are missing), speed, movement, road, company, ADS contact areas and injury (V 0.09).
  The other 6 are weak (0.05-0.16) flags of created gaps, about what chance gives.
- Outcome: complete records 11.4% injured, records with any gap 9.5% (p = 0.21); records with
  a real gap 0 of 117 injured (they are mostly "other/unknown" partners, 1% injured anyway).
- For step 4: the created gaps behave as MCAR; the real partner-contact gaps are not MCAR but
  are explained by the observed partner (MAR given the partner), so the imputation model must
  use the crash partner (and speed, movement); dropping incomplete records would lose 55% of
  them.

## 4. First look (from the script run on 5 Dec, to be shown again in order)

Only to show that the scripts work on the new table; the student goes through them in
order. Against injury: crash partner p < 0.001 (V 0.24); road type p = 0.02 (V 0.09);
movement p = 0.20; weather p = 0.47; operator present p = 0.18; Within ODD p = 0.63 (2 "no");
month Spearman 0.02.
