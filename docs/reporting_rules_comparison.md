# Step 2: old and new reporting rules (ADS)

Recorded 26 November 2026. **Finished**, with the limits in section 8.

## 1. Sources

Official order texts, supplied by the student and kept in this folder. Page numbers are the
printed ones.

| Mark | Order | Dated | In effect | File |
|---|---|---|---|---|
| O1 | First amendment | 5 August 2021 | from 12 August 2021 | `SGO_1_amendment_2021.pdf` |
| O2 | Second amendment | 5 April 2023 | from 15 May 2023 | `SGO_2_amendment_2023.pdf` |
| O3 | Third amendment | 24 April 2025 | from 16 June 2025 | `SGO_3_amendment_2025.pdf` |

The original order (29 June 2021) was not read. O1 footnote 2 states that O1 did not
substantively amend its reporting criteria or required information.

The archive file falls under the original, O1 and O2; the current file under O3. Law firm
and company commentary used in an earlier draft is no longer relied on.

## 2. Same in O1, O2 and O3

- **Crash:** physical impact between a vehicle and a road user or property that results or
  allegedly results in property damage, injury or fatality. Includes a subject vehicle that
  contributes, or is alleged to contribute, to another vehicle's impact.
- Publicly accessible US road; notice at least 10 days after the company was first served.
- ADS engaged at any time from 30 s before the crash through its conclusion. O2 and O3 add
  a definition of "engaged" that includes attempts to engage (also rejected or aborted
  ones). O1 has no such definition.
- Vulnerable road user (VRU): anyone not occupying a motor vehicle with more than three
  wheels, including motorcyclists. This supports the `crash_with` grouping.

## 3. Which ADS crashes had to be reported

| Rule | O1 | O2 | O3 |
|---|---|---|---|
| Fatality or hospital transport | 1 day + day-10 update | same as O1 | 5 days |
| VRU: injured, struck, in a damaged vehicle, or alleged to have influenced driving | 1 day + day-10 | 1 day + day-10 | **only a VRU struck by a vehicle** is a trigger; 5 days |
| Tow-away or air bag, any involved vehicle | 1 day + day-10 | 5 days (if none of the above) | 5 days |
| **All other ADS crashes** | monthly | monthly | monthly **only with property damage** that is expected to exceed $1,000, **or**, if not above $1,000, the subject vehicle was the only vehicle **or** it struck another vehicle or object |

- **O1 and O2 have no damage minimum:** every crash meeting section 2 was reportable.
- **Under O3 injury alone is not a trigger.** A crash with an injury but no hospital
  transport, fatality, VRU strike, tow-away or air bag is reportable only if it meets the
  property damage condition. For example, if another vehicle hits the ADS vehicle, damage
  is expected to be $1,000 or less and a person has a minor injury without hospital
  transport, the O3 text does not require a report. O1 and O2 did.
- NHTSA's web page overview says "certain property damage or injury". The order text above
  is more precise.

## 4. Updates and duplicates

| Rule | O1 | O2 | O3 |
|---|---|---|---|
| Monthly updates for materially new information | for all reported incidents | for all reported incidents | **only incidents reported under Request No. 1** (the 5-day group), and only for listed fields |
| Several companies, same crash | no single-reporter rule seen | each must report, even if another did | generally one, unless materially different information |
| Learned only from another company's report | no such exclusion seen | not "notice" if nothing to add | not "notice" if nothing materially different to add |
| Reports with nothing to report | monthly | monthly | no such request |

The O3 listed update fields include engagement status, highest severity alleged, subject
vehicle damage and pre-crash movement, air bag deployment and narrative.

**Consequence for the outcome:** O3 requires no routine update for a crash reported only
monthly, so an injury alleged later may be less likely to appear in the current file. The
order text read here does not say what happens if later information makes such a crash
meet Request No. 1. The size of any effect is unknown.

Confidentiality claims are allowed for system version (worded differently in each), within
ODD status and the narrative.

## 5. Corrections to earlier drafts

- **The archive is more uniform than stated before.** For ADS, O1 and O2 (and, by O1
  footnote 2, the original) require reporting every crash meeting the common conditions.
  Their differences are mainly deadlines, the "engaged" definition, "notice" and
  duplicate instructions. The main change in which crashes are reported is at O3.
- **The O3 filter is not only about no-injury crashes.** It can also leave out some crashes
  with injuries (section 3).
- Property-damage reporting did not begin in 2023, as a search summary had said.
- 62 archive rows with property damage "No" and no injury are not evidence of a damage
  threshold. On those two fields they do not appear to meet the crash definition, which
  includes alleged damage or injury. Their narratives have not been read.

## 6. What the files contain

Rows of the rebuilt table, from an inline check **not saved as a script**. Towing and air
bags: either vehicle recorded as yes. Fields differ in format between files; blank, unknown
and not applicable count as not recorded.

| | Archive (1,494) | Current (1,744) |
|---|---|---|
| Any vehicle towed | 386 (25.8%) | 859 (49.3%) |
| Any air bag deployed | 53 (3.5%) | 91 (5.2%) |
| Tow or air bag | 387 (25.9%) | 868 (49.8%) |
| Injury, among tow or air bag | 59 of 372 (15.9%) | 128 of 853 (15.0%) |
| Injury, among neither recorded | 81 of 1,094 (7.4%) | 50 of 863 (5.8%) |
| Injury, all with known status | 140 of 1,466 (9.5%) | 178 of 1,716 (10.4%) |

- No significance tests were run.
- Within both groups the injury share is lower in the current file, yet overall it is
  higher, because the current file has more tow or air bag rows. The similar overall rates
  hide a different mix of crashes.
- Tow-away was reportable under all three orders. Dropping other crashes under O3 would
  raise the tow share, but how much of the difference that explains is unknown. Companies,
  places, time, forms or real changes could also contribute.

## 7. Conclusion and recommendation

**Student's decision (26 November 2026), replacing the pooled recommendation below:** use
the current file only in the main analysis and keep the archive for later. The limits of
the third amendment described above still apply. The pooling advice below is relevant only
if the archive is brought back.

**Established from the order texts:** the two files were collected under different rules
for which crashes to report and which reports to update.

**Inference:** whether a crash enters the current file can depend on who struck whom, on
the number of vehicles and on severity, so it may be related to `sv_movement`,
`speed_mph`, `crash_with` and `injury`. The direction and size of the effect on injury
rates and odds ratios cannot be determined from the rules.

- Pooling is possible only with this stated as a **main limitation**.
- Main model on pooled data; repeat it for each file where there are enough injury cases
  and compare odds ratios, especially for `sv_movement`, `speed_mph` and `crash_with`.
  File is confounded with time, so differences cannot be attributed to the rules alone.
- `source_file` can adjust for a difference in overall injury level. **It does not correct
  which crashes were reported.**
- Do not restrict to tow or air bag crashes as a fix, and do not use them as predictors.
- The data cannot be filtered reliably to one common rule: neither file records damage in
  dollars or has a field for which vehicle struck the other.

## 8. Limits

- The original order's text was not read (see section 1).
- Read: definitions, instructions and requests of O2 and O3, and O1 as supplied in full.
  Not compared: service lists (which companies had to report), appendices and report forms.
