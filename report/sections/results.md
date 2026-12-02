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
"Proceeding Straight" have a speed of zero. We keep them as reported and will check later
whether they change the results.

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
test. We will fill in missing predictor values only after the exploratory analysis.

## Exploratory Analysis

*Not computed yet.*

## Confirmatory Analysis

*Not computed yet.*

## Features and Dimension Reduction

*Not computed yet.*

## Models and Evaluation

*Not computed yet.*
