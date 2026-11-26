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

## Missing Data Analysis

*Not computed yet.*

## Exploratory Analysis

*Not computed yet.*

## Confirmatory Analysis

*Not computed yet.*

## Features and Dimension Reduction

*Not computed yet.*

## Models and Evaluation

*Not computed yet.*
