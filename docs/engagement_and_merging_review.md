# "Verified Not Engaged" reports, and how others merge the files

Recorded 26 November 2026. Counts rechecked after keeping the blank-ID rows (3,238 rows).
The main analysis now uses the current file only: the 51 reports below are all in it, and
the sensitivity analysis only needs current-file cases.

## 1. The two columns

| Column | Meaning | Files |
|---|---|---|
| `Automation System Engaged?` | ADS, ADAS or unknown | Both, defined differently |
| `Engagement Status` | Highest engagement status from 30 s before the crash until it ends | Current only |

51 current rows have ADS in the first and "Verified Not Engaged" in the second.

## 2. Reading of all 51 narratives

Read in full by the AI tool, not yet checked by the student. All are report version 1, none
is fully redacted, and each narrative is different. NHTSA says reports may be unverified.

| Narrative says | Reports |
|---|---|
| Manual mode, or self-driving switched off, at or just before impact | 50 |
| ADS engaged at impact, vehicle parked (`30270-11502`, contradicts its label) | 1 |

- Usual sequence: ADS in use, switch to manual, crash. A test driver or operator was
  usually in control. In some crashes this was later manual driving (for example parking).
- Some narratives say only that the vehicle "transitioned" to manual, not who did it.
- The reason for the switch is usually not stated. Stated examples: unmarked lane closure
  (`30530-11597`), object falling from a truck (`34952-14990`), operator wrongly thinking a
  stop was required (`30291-17071`). A nearby hazard in a narrative is not by itself
  evidence that it caused the switch.
- Reporting companies: Waymo 41, Nuro 4, Stack AV 2, Aurora 1, Beep 1, Motional 1, Zoox 1.
- Operator type: in-vehicle 48, in-vehicle and remote 2, none 1.
- Injury: 7 of 51 yes (13.7%), 44 no. All current rows: 10.4%. Not tested; small group.

**Official condition:** all three amendments cover crashes where ADS was engaged at any
time from 30 s before the crash through its conclusion; the second and third also count
attempts to engage (see [reporting rules](reporting_rules_comparison.md)).

**Interpretation (inference):** that condition is why these reports are in the data. The
label seems to describe the moment of impact, although the dictionary defines it over the
whole period, where use within those 30 s should count as engaged. Many narratives do not
give the timing, so the condition is not confirmed for each of the 51.

## 3. The same wording in other rows

Search over the narratives of all kept rows, case-insensitive, after collapsing spaces:

```
time of (?:the )?impact[^.]{0,160}?(?:not engaged|in manual mode)|operating in manual mode|(?:was|vehicle) in manual mode
```

| Group | Matching rows |
|---|---|
| Current, Verified Not Engaged | 43 of 51 |
| Current, Verified Engaged | 10 of 1,689 |
| Current, Alleged Engaged or Unknown | 0 of 4 |
| Archive | 71 of 1,494 |

**These are matches, not confirmed cases.** Only a few excerpts from the last groups were
checked, including a "Verified Engaged" report saying ADS was off at impact. The search
misses cases (43 found against 50 by reading) and could match wording about another
situation. Redacted narratives cannot be searched (1 current Verified Engaged row and 14
archive rows are fully redacted). The search was run once and is not saved as a script.

## 4. Recommendation (replaces "remove the 51 rows")

Removing only the 51 would probably leave similar crashes in both files, because the
archive has no `Engagement Status`.

- **Main analysis:** keep them, following step 3 of the brief. Call the population
  "reported ADS crashes", not crashes that all happened while the car drove itself.
  `speed_mph` and `sv_movement` may reflect human driving in some rows.
- **Sensitivity analysis:** review likely manual-driving cases in both files, remove the
  confirmed ones and check whether the results change.

**Decision:** the student agreed to record this recommendation (26 November 2026). It
needs no change to the build script. The case review and sensitivity analysis are not done.

## 5. How others combine archive and current files

No column-matching method was found in the NHTSA page and dictionaries that were read.
The other sources were found by web search and read through a web-reading helper that
returned summaries, so check them directly before citing. It read selected files only.

| Source | Type | Merging | Manual-driving cases |
|---|---|---|---|
| [sgotools](https://github.com/syunz0531/sgotools) | Software package; its paper was not read | Default keeps shared columns, option keeps all; maps old and new injury grades | Kept by default; optional filter on `Engagement Status` |
| [robotaxi-city-injury](https://github.com/subash28kumar/robotaxi-city-injury) | Study code | Selected fields mapped by hand; rows with blank incident ID kept | Removes Verified Not Engaged and manual-mode narrative matches |
| [nhtsa-autonomous-driving-crashes](https://github.com/TaeyanG4/nhtsa-autonomous-driving-crashes) | Kaggle data project | Does not merge old and new data for now | No filter found in pages read |
| [arXiv 2610.42121v2](https://arxiv.org/html/2610.42121v2) | Preprint, no review stated; about two thirds read | Combines both; column matching not described in the part read | Has a "verified engaged" filtering step |

No sign of peer review was found for the two code sources analyzed (the first two rows).
These are examples, not an accepted standard. No weather mapping was seen in what was read.

- sgotools reports the same ADS conflict, 44 cases in its older snapshot.
- Unresolved: the Kaggle project reports 38 Report IDs shared between old and new data.
  The two ADS files here share none; its count may cover different files.
