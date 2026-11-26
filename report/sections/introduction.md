# Introduction and Data Source

## Problem and Aim

Some vehicles have an automated driving system (ADS), which can perform the whole driving
task, at least under certain conditions. NHTSA requires certain manufacturers and
operators to report some crashes involving these vehicles [1], [2].

Our question is: **among reported crashes, which circumstances are linked to a higher or
lower chance of a reported injury?** Here, "chance" means the share of reported crashes
that include an injury.

The study cannot show that a circumstance causes injury. It also cannot show how likely a
vehicle is to crash, because the report counts are not adjusted for the number of vehicles
or the distance they drove [1].

## Data Source

We use NHTSA's current file of ADS crash reports [1]. We downloaded it on 26 November 2026;
the server dated the file 16 November 2026. According to NHTSA, the current files cover 16
June 2025 to 15 October 2026. In our cleaned data, crash dates range from April 2025 to
October 2026.

NHTSA also provides an archive of older reports. Before building any model, we decided not
to use it, because its reporting rules were different. Under the older rules, companies had
to report every ADS crash that met the general conditions. The current rules leave out some
of these crashes [2], [4], [5].

## Which Crashes Are Reported

Under the current rules [2], one condition is that the crash happened on a publicly
accessible U.S. road and the ADS was in use at some time from 30 seconds before the crash
until it ended. Other conditions also apply.

A company has five days from learning about such a crash to report it when the crash
involved any of these: a death, a
person taken to hospital, a vehicle hitting a pedestrian, cyclist or other vulnerable road
user, an air bag opening, or a vehicle being towed away.

Other such crashes are reported monthly only if they caused property damage and at least
one of these is true:

- the damage is expected to be more than \$1,000;
- the ADS vehicle was the only vehicle involved; or
- the ADS vehicle struck another vehicle or an object.

This means that an injury alone does not make a crash reportable.

## Variables

The outcome we study (the dependent variable) is **injury**: yes or no. It is based on the
most serious injury *claimed* in the report [3]. \tref{tbl:vars} lists the variables that
may be used to study it. These are called candidate predictors. The course allows at most
five categorical variables.

| Variable | Type | Meaning |
|:---------|:-----|:----------------------------|
| Crash partner | categorical | What the ADS vehicle hit or was hit by |
| Road type | categorical | Type of road |
| Movement | categorical | What the ADS vehicle was doing before the crash |
| Operator type | categorical | Who operated or supervised it |
| Within ODD | categorical | Was it within its design conditions? |
| Speed | numeric | Reported speed in miles per hour |
| Model year | numeric | Model year of the vehicle |
| Hour | numeric | Hour of the crash |
| Month | numeric | Month of the crash |
| ADS contact areas | count | Areas marked on the ADS vehicle |
| Partner contact areas | count | Areas marked on the other party |
| Weather flags | count | Number of weather options marked |

: Candidate predictors {#tbl:vars .wide}

ODD means *operational design domain*: the conditions in which the system is designed to
work.
