# Introduction and Data Source

## Problem and Aim

Some vehicles have an automated driving system (ADS), which can perform the whole driving
task, at least under certain conditions. NHTSA requires certain manufacturers and
operators to report some crashes involving these vehicles [1], [2]. Our question is:
**among reported crashes, which circumstances are linked to a higher or lower share of
crashes with a reported injury?** The study cannot show that a circumstance causes injury,
or how likely a vehicle is to crash, because the counts are not adjusted for the distance
driven [1].

## Data Source

We use NHTSA's current file of ADS crash reports [1], downloaded on 26 November 2026, with
crashes from April 2025 to October 2026. Under the current rules [2], a crash is reported
within five days if it involved a death, a hospital visit, a vulnerable road user, an air
bag or a towed vehicle, and otherwise monthly only if it caused property damage and met
further conditions. An injury alone therefore does not make a crash reportable. The older
archive file was collected under different rules [4], [5], so we did not use it for the
main analysis; we used it only to repeat the tests and to check the models.

## Variables

The outcome (dependent variable) is **injury**: yes or no, based on the most serious
injury *claimed* in the report [3]. \tref{tbl:vars} lists the candidate predictors; the
course allows at most five categorical variables, and we use five. ODD
(*operational design domain*) means the conditions in which the system is designed to
work; Within ODD was later dropped because it is almost constant.

| Variable | Type | Meaning |
|:---------|:-----|:--------|
| Crash partner | cat. | What the ADS vehicle collided with |
| Road type | cat. | Type of road |
| Movement | cat. | What the ADS vehicle was doing |
| Operator type | cat. | Who operated or supervised it |
| Company | cat. | Company that sent the report |
| Within ODD | cat. | Within its design conditions? |
| Speed | num. | Speed in miles per hour |
| Model year | num. | Model year of the vehicle |
| Hour, month | num. | Time of the crash |
| Contact areas | count | Areas hit, ADS vehicle or partner |

: Candidate predictors {#tbl:vars}
