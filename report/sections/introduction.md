# Introduction and Data Source

## Problem and Aim

NHTSA requires identified manufacturers and operators to report certain crashes involving
vehicles with automated driving systems [1], [2]. Our aim is to find which reported
circumstances are associated with whether a crash has any reported injury. The study does
not estimate causes, and it does not estimate crash risk, because the reports are not
normalized by the number of vehicles or the distance driven [1].

## Data Source

We use NHTSA's current ADS incident report file [1], downloaded on 26 November 2026
(server date 16 November 2026). NHTSA describes the current files as covering 16 June 2025
to 15 October 2026; incident months in the cleaned data run from April 2025 to October
2026. NHTSA also publishes an archive of earlier reports. We excluded it before any
modelling: earlier versions of the reporting order required reports of all qualifying ADS
crashes, whereas the current one does not [2], [4], [5].

A report requires, among other conditions, a crash on a publicly accessible U.S. road with
the ADS engaged at some time from 30 s before the crash to its end [2]. Fatality, hospital
transport, a struck vulnerable road user, air bag deployment or a tow-away triggers a
report within five days. Any other such crash is reported monthly only if it caused
property damage expected to exceed \$1,000, or, for smaller damage, if the ADS vehicle was
the only vehicle involved or struck another vehicle or object [2].

## Variables

The dependent variable is **injury** (yes or no), taken from the highest alleged injury
severity [3]. The candidate predictors are in \tref{tbl:vars}; the course allows at most
five categorical ones.

| Variable | Type | Meaning |
|:---------|:-----|:----------------------------|
| Crash partner | categorical | What was in the crash with the ADS vehicle |
| Road type | categorical | Type of road |
| Movement | categorical | ADS vehicle's pre-crash movement |
| Operator type | categorical | Who operated or supervised |
| Within ODD | categorical | Within the design domain |
| Speed | numeric | Reported speed, mph |
| Model year | numeric | Vehicle model year |
| Hour | numeric | Hour of the incident |
| Month | numeric | Month of the incident |
| ADS contact areas | count | Marked areas, ADS vehicle |
| Partner contact areas | count | Marked areas, other party |
| Weather flags | count | Marked weather options |

: Candidate predictors {#tbl:vars .wide}
