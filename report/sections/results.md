# Results

## Data Cleaning

\tref{tbl:flow} shows how many records remained after each step. Injury status is known for
1,716 records. Of these, 178 (10.4%) report an injury. This means the data are
*imbalanced*: there are far fewer injury cases than no-injury cases.

| Step | Records |
|:-----|--------:|
| Original file | 1,792 |
| Latest version of each report | 1,745 |
| ADS named as the engaged system | 1,745 |
| One per crash ID and vehicle ID | 1,744 |
| Known injury status | 1,716 |
| Injury reported | 178 |

: Building the data set {#tbl:flow}

Injury status is unknown for 28 records. Very few predictor values are marked as missing
(\tref{tbl:missing}). Speed, model year and hour have none. However, this does not mean
that all information is known. For example, unknown crash partners are in the
"Other/unknown" group. Also, a count of zero contact areas only means that no area was
marked.

| Variable | Missing records |
|:---------|----------------:|
| Within ODD | 15 |
| Road type | 1 |
| Movement | 1 |

: Missing predictor values among 1,744 records {#tbl:missing}

The ODD variable is almost the same for every record: 1,727 say "Yes", only 2 do not, and
15 are missing. Some road types, vehicle movements and operator types are very rare. We are
not using the weather count for now. The file has some weather options, such as "Partly
Cloudy", that this count does not include.

We removed 47 older versions of reports and one duplicate. The duplicate is a crash that
two companies reported for the same vehicle. Both reports hide the same answer, so no
information was lost. We found no repeated report IDs, no impossible values and no labels
written in different ways. However, 16 records have a speed that contradicts the
movement: 11 vehicles marked "Stopped" have a speed above zero (1 to 27 mph), and 5 marked
"Proceeding Straight" have a speed of zero. We keep them as reported; leaving them out
changes no test result (see Confirmatory Analysis).

## Missing Data Analysis

**Within ODD.** All 15 missing values are answers that the company asked NHTSA to keep
confidential. They come from six companies; all 8 reports from Nuro are affected, but
none of the 1,441 Waymo reports (\fref{fig:miss}a). The share of missing values clearly
differs between companies (permutation test: chi-square 1,556.4, p = 0.0001, Cramér's
V = 0.95). Little's test also rejects missing completely at random (chi-square 26.9, df 6,
p = 0.00015). Because that test assumes normal data and ODD is almost constant, we treat it
as supporting evidence. The missing ODD values therefore depend on the company. We cannot
test whether they also depend on the hidden answer.

**Injury.** The 28 unknown injury statuses are not random either. They are more common for
Zoox (9 of 93, 9.7%) than for Waymo (18 of 1,441, 1.2%) (\fref{fig:miss}b; chi-square
72.6, p = 0.038, Cramér's V = 0.20). In a logistic regression (\tref{tbl:logit}), the odds
of a missing injury status are higher for Zoox, when the crash partner is a vulnerable
road user, and at higher speed. With only 28 events, these estimates are uncertain.

| Variable | Odds ratio | 95% interval |
|:---------|-----------:|:-------------|
| Zoox (against Waymo) | 9.18 | 3.69 to 22.85 |
| Vulnerable road user | 5.14 | 1.60 to 16.53 |
| Speed, per 10 mph | 1.38 | 1.04 to 1.82 |
| Night or early morning | 1.06 | 0.47 to 2.39 |
| No operator | 1.59 | 0.45 to 5.66 |

: Odds of an unknown injury status (28 of 1,744 records) {#tbl:logit}

![Share of records with a missing value, by company. The number of records is in
brackets.](figures/03_missing_by_company.pdf){#fig:miss width=75%}

We do not fill in the missing injury status, because it is the outcome we study. These
records leave the modelling data. If all 28 were injuries, the injury share would be 11.8%
instead of 10.2%. Road type and movement each have one missing value, which is too few to
test. They are filled in after the exploratory analysis (see Imputation).

## Exploratory Analysis

**Numeric variables.** Speed is zero in 51.5% of records and strongly skewed, as are model
year and the number of ADS contact areas (\tref{tbl:numeric}). Most model years are 2024
or later (92.6%). Because of this, we avoid methods that assume normal data. We therefore
grouped each variable into bands and compared the injury rate in each band
(\fref{fig:uni}). Speed, hour of day and model year show little pattern: the rates stay
between 8% and 14%, close to the overall 10.4%, and the intervals overlap. The number of
contact areas is different. With 2 or more contact areas on the ADS vehicle, 23% of records
(21 of 90) have an injury, against 10% with 0 or 1. With 2 or more contact areas on the
partner, it is 36% (20 of 56), against 9% to 10%. This also holds when the crash partner is
a light vehicle (37% and 35% against 11%), so it is not only an effect of crash partner.

| Variable | No injury | Injury | Median | Skew |
|:---------|----------:|-------:|-------:|-----:|
| Speed (mph) | 6.26 | 6.74 | 0 | 2.43 |
| Model year | 2024.02 | 2023.76 | 2024 | -2.18 |
| Hour | 12.75 | 13.26 | 13 | -0.32 |
| Month | 6.63 | 6.79 | 7 | -0.13 |
| ADS contact areas | 1.05 | 1.17 | 1 | 6.01 |
| Partner contact areas | 0.87 | 1.02 | 1 | 0.10 |

: Numeric variables: mean by injury status, overall median and skew (1,716 records) {#tbl:numeric}

\begin{figure*}[t]
\centering
\includegraphics[width=0.95\textwidth]{figures/04_numeric_bands.pdf}
\caption{Numeric variables in bands. Top: number of records. Bottom: injury rate with a 95\%
interval; the dotted line is the overall rate (10.4\%).}
\label{fig:uni}
\end{figure*}

**Correlations.** The Spearman correlations between numeric variables are small. The
largest is between speed and partner contact areas (-0.36). It has a simple reason: 264
records have no partner contact area, and 87% of them involve a fixed object or an unknown
partner. Their mean speed is 13.6 mph, against 5.0 mph for the others. The correlations with
injury are at most 0.10 (ADS contact areas). This is low because most records have exactly
one contact area; the link is in the small group with 2 or more.

**Categorical variables.** Crash partner has the strongest link with injury
(\tref{tbl:cat}, \fref{fig:circ}). Of the 43 crashes with a vulnerable road user, 21 (49%)
involve an injury, against 12% for light vehicles, 6% for fixed objects or animals and
3% for heavy vehicles. The odds of injury for a vulnerable road user are 7.0 times those for
a light vehicle (95% interval 3.8 to 13.1). Parking lots have far fewer injuries than streets
(1.4% against 11.2%; odds ratio 0.11, interval 0.03 to 0.45). Vehicle movement and operator
type show no clear link. For road type, movement and operator type, 40% to 50% of the cells
have expected counts below 5, so the chi-square p-values are rough; permutation p-values
agree (0.042, 0.21 and 0.25).

| Variable | Chi-sq. | df | p | V |
|:---------|--------:|---:|--:|--:|
| Crash partner | 100.8 | 4 | <0.0001 | 0.24 |
| Road type | 15.1 | 6 | 0.019 | 0.09 |
| Vehicle movement | 17.1 | 13 | 0.19 | 0.10 |
| Operator type | 4.7 | 4 | 0.32 | 0.05 |
| Company | 0.5 | 1 | 0.48 | 0.02 |

: Chi-square tests against injury; V is Cramér's V; company is Waymo or other {#tbl:cat}

![Injury rate by crash circumstance, with the number of injuries out of records and a 95% interval. Levels with fewer than 30 records are not shown.](figures/04_rates_by_circumstance.pdf){#fig:circ width=100%}

Injury rates are similar for Waymo and other companies (10.6% and 9.2%) and for 2025 and
2026 (11.0% and 10.1%), so company and year do not look like confounders here. However,
operator type mostly shows which company reported: Cramér's V between them is 0.65.

## Imputation

Logistic regression recovered the most hidden values (\fref{fig:imp}): 74% for road type and
72% for vehicle movement, against 69% and 65% for k-NN, and 68% and 43% for the most common
value. We used it to fill in the 17 missing values: one road type (street), one vehicle
movement (proceeding straight) and the 15 hidden Within ODD answers ("Yes"). The last is
only an assumption, because the companies hid the answer. Even the best method guesses
wrong about a quarter of the time, so the filled-in values are uncertain.

![Share of hidden known values that each method recovered (mean of 30 repeats; bars show one standard deviation).](figures/05_imputation_accuracy.pdf){#fig:imp width=100%}

After filling in, the share of every category changed by less than 0.04 percentage points, so
the distributions are practically the same as before. The chi-square tests against injury
were also almost unchanged (road type 15.13 without and 15.12 with the filled-in value;
vehicle movement 17.12 and 17.12).

## Confirmatory Analysis

**Assumptions.** Each record is a different vehicle in a different crash, so the records are
independent. The expected counts were too small in two tables: vulnerable road users against
other partners (4.5 expected injuries), where we used Fisher's exact test, and road type with
its 7 levels, three of which have 5 or fewer records. We therefore grouped road type by meaning
into 4 groups (parking lot or garage; street and other; intersection; highway). Model year,
hour and speed were clearly not normal (Shapiro-Wilk p < 0.0001), and log, Yeo-Johnson and
the Lambert W transform for heavy tails [6] did not help. However, the groups are large enough
for the means to be nearly normal (178 and 1,538 records; model year needs 167). We used
Welch's t-test, because the groups differ greatly in size and model year varies more in the
injury group (SD 1.44 against 1.08 years). The odds ratios for contact areas differed between
crash partners (Breslow-Day p < 0.001), so we also tested contact areas within crashes with a
light vehicle.

| Question | Test | Holm p | Effect | Strength |
|:---------|:-----|-------:|:-------|:---------|
| Crash partner, 5 groups | chi-sq. 100.8 | <0.0001 | | V 0.24 |
| Vulnerable road user vs other | Fisher | <0.0001 | OR 9.2 (5.0 to 17.1) | phi 0.20 |
| Road, 4 groups | chi-sq. 12.7 | 0.027 | | V 0.09 |
| Parking vs other roads | chi-sq. 12.5 | 0.002 | OR 0.16 (0.05 to 0.51) | phi 0.09 |
| 2+ ADS contact areas$^a$ | chi-sq. 33.9 | <0.0001 | OR 4.9 (2.7 to 8.8) | $\gamma$ 0.67 |
| 2+ partner contact areas$^a$ | chi-sq. 26.2 | <0.0001 | OR 4.5 (2.4 to 8.3) | $\gamma$ 0.65 |
| Speed 0 vs moving | chi-sq. 0.7 | 0.73 | OR 1.1 (0.8 to 1.6) | phi 0.02 |
| Model year | Welch t | 0.078 | -0.26 years (-0.48 to -0.04) | |
| Hour | Welch t | 0.73 | +0.5 hours (-0.6 to 1.6) | |
| Speed of moving vehicles | Welch t | 0.50 | +2.0 mph (-0.8 to 4.8) | |

: Confirmatory tests (12 in total, Holm-adjusted; contact areas over all records not shown); $^a$ crashes with a light vehicle; $\gamma$: gamma over 0, 1, 2+ areas {#tbl:tests .wide}

**Results.** The tests confirm what the figures show (\tref{tbl:tests}). The injury share
differs strongly between crash partners, and crashes with a vulnerable road user involve an
injury far more often (49% against 9%). Road type matters too, through parking places (2.0%
against 11.2%). With 2 or more contact areas an injury is much more common, also within crashes
with a light vehicle (37% and 35% against 11%). Speed, model year and hour show no significant
difference after the Holm correction; model year comes closest (vehicles in injury crashes are
a quarter of a year older, p = 0.019 before the correction), but this comes from one company
(see below). The bootstrap and permutation
tests give the same answers. The odds ratios show strong links (9.2 for vulnerable road users),
while phi and V look small, because they cannot get near 1 when only 10% of records are
injuries.

**Blocking, interactions and Simpson's paradox.** Adding road type as a block reduced the
spread of moving speed (residual SD 12.6 to 10.6 mph) and the difference to +1.0 mph. For model
year, company did not work as a block, because the difference is not the same in every company
(interaction p = 0.019). It comes from Zoox alone: Zoox injury crashes involve older vehicles
(8 of 28 injured for model years 2017 and 2019, 3 of 56 for 2024 and 2026). Without Zoox the
difference disappears (p = 0.51), and the archive shows the same. So there is no general link
between model year and injury. We also split each of the 6 significant two-group results by
company, crash partner, road group, stopped or moving, and year. No result changed direction in
any subgroup (Gail-Simon test) or differed in size (Breslow-Day test), so there is no Simpson's
paradox. Part of the parking effect comes from its crash partners (odds ratio 0.22 given crash
partner), and the contact-area link is stronger within companies (odds ratios 8.4 and 6.3).

**Robustness and replication.** We chose these questions after looking at the same data, so
the p-values are too optimistic. We therefore repeated all 12 tests on the archive file,
which holds 1,466 other crashes from 2021 to 2025. All 8 significant results were significant
there too, in the same direction and of similar size (for example, odds ratio 6.3 for
vulnerable road users and 0.18 for parking). Only stopped against moving differed: in the
archive, stopped vehicles had fewer injuries (7.1% against 13.1%). The reporting rules changed
between the files, so we draw no conclusion about speed. The archive also shows older vehicles
in injury crashes, but again only because of Zoox. In the current file, no conclusion
changed when we left out the 16 contradictory records or the 51 "Verified Not Engaged"
records, or counted the 28 unknown injury statuses all as injuries or all as none, except
that model year became significant in the last case. Follow-up residuals showed that crashes
with heavy vehicles also have fewer injuries than expected, and a trend test confirmed that
the injury share rises with the number of contact areas (p < 0.001). The tests that found
nothing could detect differences of about 0.3 years, 1.6 hours or 4 mph, so smaller
differences cannot be ruled out. These are associations among reported crashes, tested one
variable at a time.

## Features and Dimension Reduction

*Not computed yet.*

## Models and Evaluation

*Not computed yet.*
