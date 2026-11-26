# Results

## Data Cleaning

\tref{tbl:flow} shows how the analysis data set was built. Among the 1,716 records with a
known response, 178 (10.4%) report an injury, so the classes are imbalanced.

| Step | Records |
|:-----|--------:|
| Raw file | 1,792 |
| Latest version of each report | 1,745 |
| ADS reported as engaged system | 1,745 |
| One per incident and vehicle | 1,744 |
| Known injury status | 1,716 |
| Injury reported | 178 |

: Construction of the analysis data set {#tbl:flow}

Besides the 28 records with an unknown response, explicitly missing predictor values are
rare (\tref{tbl:missing}); speed, model year and hour have none. Not all information is
necessarily known: unknown crash partners fall in "Other/unknown", and a zero count of
contact areas means only that no area was marked.

| Variable | Missing records |
|:---------|----------------:|
| Within ODD | 15 |
| Road type | 1 |
| Movement | 1 |

: Explicitly missing predictor values, among 1,744 records {#tbl:missing}

Within-ODD status is almost constant (1,727 "Yes", 2 not "Yes", 15 missing). Several
levels of road type, movement and operator type are very rare. The weather count is set
aside for now: the file has weather options, such as "Partly Cloudy", that it does not
include.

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
