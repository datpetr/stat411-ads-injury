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
further conditions. An injury alone therefore does not make a crash reportable. A crash
counts if the ADS was engaged at any time from 30 seconds before it [2]; in 51 reports a
safety driver took over just before impact ("Verified Not Engaged"). We keep them, because
they belong to this population and the situation often arose while the ADS was driving;
leaving them out changes no conclusion. The older
archive file was collected under different rules [4], [5], so we did not use it for the
main analysis; we used it only to repeat the tests and to check the models.

## Variables

Each record is one ADS vehicle in one crash. The outcome (dependent variable) is
**injury** of any involved person, based on the most serious injury confirmed *or
claimed* in the report [3]: "yes" for minor to fatal injuries, "no" for no injury or
property damage only; an unknown status is missing. About one crash in ten reports an
injury, so the outcome is imbalanced. The candidate predictors (independent variables)
are in \tref{tbl:vars}, with their NHTSA definitions [3]. The course allows at most five
categorical variables; we use five, and record the operator as present or not. We keep
weather because the sensors of a self-driving car may react to rain or fog differently
from a human driver. We dropped two more fields after the exploratory analysis showed no
link with injury: Within ODD (whether the car was within its *operational design domain*,
the conditions it is built for; 1,727 "yes", 2 "no", 15 hidden by the company; Fisher
p = 1.0) and the month (point-biserial r = 0.02, flat injury rate across months).

| Variable | Type | Meaning |
|:---------|:-----|:--------|
| Crash partner | cat. | What the ADS vehicle hit |
| Road type | cat. | Type of road |
| Movement | cat. | What it did before the crash |
| Company | cat. | Company that sent the report |
| Weather | cat. | Most severe condition reported |
| Operator present | binary | Safety driver or remote operator |
| Speed | num. | Speed at the crash (mph) |
| Model year | num. | Model year of the vehicle |
| Hour | num. | Time of the crash |
| Contact areas | count | Areas hit, ADS vehicle or partner |

: Candidate predictors {#tbl:vars}
