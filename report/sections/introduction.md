# Introduction and Data Source

At the current time, thare are vehicles that have an unmanned driving system (ADS) feature, which can execute the whole driving
task under specific conditions and instructions. NHTSA requires companies and operators to report some crashes having these vehicles [1], [2]. Main project question is: **among reported crashes, which circumstances are associated to a higher or lower rate of crashes with a reported injury?** The study is not capable to show sources, or how likely a vehicle is to have a road accident, since the data does not provide a driven distance of every vehicle [1].

NHTSA's current file of ADS crash reports [1] are utilizied, downloaded on 26 November 2026, including crashes from April 2025 to October 2026. According to the current rules [2] (taken from a source page), a crash is recieved within five days if it includes a fatal outcome, a hospital visit, a vulnerable road user, an air bag or a towed vehicle, and in the differnt case monthly only if it made significant damage and met further
conditions; an injury alone does not sufficient a crash to be reported. The older archive file was gathered under different regulations [4], [5], so it was used only for plausability check of the models.

Every observation is one ADS vehicle in one crash. The target (dependent) variable is **injury** of any associated person, verified or claimed [3] (yes: minor to fatal; no: none or substantial damage
only). The possible predictors are in \tref{tbl:vars}.

| Variable | Type | Meaning |
|:---------|:-----|:--------|
| Crash partner | cat. | What the ADS vehicle hit |
| Road type | cat. | Road type |
| Movement | cat. | Last actions before the crash |
| Company | cat. | Which company sent the report |
| Weather | cat. | Worst weather condition reported |
| Operator present | binary | In-vehicle or remote operator |
| Speed | num. | Speed at the crash (mph) |
| Model year | num. | Manufactured year of the vehicle |
| Hour | num. | Time of the crash |
| Contact areas | count | Contact areas, ADS vehicle or partner |

: Candidate predictors {#tbl:vars}
