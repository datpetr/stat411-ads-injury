# Introduction and Data Source

Some vehicles have an automated driving system (ADS), which can perform the whole driving
task under certain conditions. NHTSA requires manufacturers and operators to report some
crashes involving these vehicles [1], [2]. Our question is: **among reported crashes, which
circumstances are linked to a higher or lower share of crashes with a reported injury?** The
study cannot show causes, or how likely a vehicle is to crash, because the counts are not
adjusted for the distance driven [1].

We use NHTSA's current file of ADS crash reports [1], downloaded on 26 November 2026, with
crashes from April 2025 to October 2026. Under the current rules [2], a crash is reported
within five days if it involved a death, a hospital visit, a vulnerable road user, an air bag
or a towed vehicle, and otherwise monthly only if it caused property damage and met further
conditions; an injury alone does not make a crash reportable. The older archive file was
collected under different rules [4], [5], so we use it only to repeat the tests and to check
the models.

Each record is one ADS vehicle in one crash. The dependent variable is **injury** of any
involved person, confirmed or claimed [3] (yes: minor to fatal; no: none or property damage
only). The candidate predictors are in \tref{tbl:vars}.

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
