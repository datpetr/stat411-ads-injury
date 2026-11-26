# Cross-file duplicate check

Recorded 26 November 2026. Script: `src/comparison/03_cross_file_duplicates.py`.
The main analysis now uses the current file only; this note is kept for later.

## Result

**No cross-file duplicate was found.** The table needs no change.

## Exact matches

Searched at three stages: all versions, latest version, and latest version ADS only. City
capitalisation is ignored. Rows with a blank key field are skipped.

| Rule | Matches between files |
|---|---|
| Report ID | 0 |
| Incident ID + vehicle ID (step 4 rule) | 0 |
| Incident ID | 0 |
| Vehicle ID + month + time | 0 |
| Company + month + time + city | 0 |
| Month + time + city, any company | 0 |

- The files share 229 vehicle IDs, so these IDs can be compared across files.
- They share **no** incident ID. NHTSA says these IDs can be inaccurate or unavailable, so
  zero matches on incident ID alone proves little. The other rules and near search matter.
- Company names differ between files, so the any-company rule covers that case.

## Near matches

Same month and city, times at most 15 minutes apart (ADS, latest version): **5 pairs**,
none with the same vehicle ID. All are June 2025 in San Francisco. The AI tool read both
narratives of each pair; **none describes the same crash** (different setting, crash
partner or sequence). Pairs: `reports/comparison/03_near_matches.csv`.

Both files hold incidents from April to June 2025 (current from April 2025, archive to
June 2025).

## Limits

The search can miss a duplicate if the two reports differ in month or city spelling, have a
blank city or time, have times more than 15 minutes apart (including across midnight) and
also fail the vehicle ID rule.

## Also found: one crash, two rows, within the archive

`30270-10977` (Waymo, Jaguar) and `30610-10999` (Zoox, Toyota): June 2025, 14:12, San
Francisco. Both narratives describe an e-scooter rider touching one vehicle and then the
other, with opposite travel directions that fit each other. **Inference from the
narratives:** this is one crash involving both companies' vehicles. NHTSA gave them
different incident IDs.

- Keep both rows: they are different self-driving vehicles, which the brief's unit counts
  separately.
- For grouped cross-validation they are currently in **different groups**, so one could be
  in training and the other in testing. Giving them one group would need a manual
  override. Not applied; student's decision.
- Incident IDs can therefore miss links. The number of other such cases is not known; only
  this one was noticed, while reading the near matches.
