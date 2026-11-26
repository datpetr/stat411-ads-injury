# Work log

What was done, what was decided and who decided. Newest day at the bottom. "AI" is Claude
Code (Claude Sonnet 5.5); "student" is the author of the project.

## 2026-11-26

### Set-up and data
- AI created the project, a `uv` environment and the build script.
- AI downloaded both NHTSA ADS files and the current data dictionary. The student asked
  about the source; the official page's links were checked in a browser and match.
- The current file is newer than the one behind the brief (1,792 rows, not 1,595). The
  student's own cleaned table is not in the project.

### Understanding the two files (current and archive)
- First table: both files stacked on the 89 shared column names.
- Student approved keeping the 11 blank-ID reports separate (archive rows).
- Archive data dictionary downloaded (student approved). Column comparison:
  [column harmonization](column_harmonization.md).
- All 51 "Verified Not Engaged" narratives read by AI. Student agreed to keep them in the
  main analysis, with a later sensitivity analysis:
  [engagement review](engagement_and_merging_review.md).
- Other people's merge code (sgotools, a robotaxi study) was read, not run.
- No cross-file duplicate found: [cross-file check](cross_file_duplicates.md).
- Reporting rules compared from the official first, second and third amendments, which the
  student downloaded: [reporting rules](reporting_rules_comparison.md).

### Decision: current file only
- **Student decided** to use the current file only (recent crashes, current rules), before
  any modelling. The archive is kept for later. This changes the brief.
- Build script now reads one file per run. Both per-file tables have the same values as the
  earlier combined table. Combined files removed; comparison work moved to
  `src/comparison/` and `reports/comparison/`.
- Committed as `a493c4d` and merged into `master` (not pushed).

### Paper and records
- AI created the paper draft (`paper/`, built by `src/paper.py`), this log, the
  [requirements checklist](planning/paper_requirements.md) and the
  [number sources](planning/numbers.md), following the STAT499 layout.

### Corrections made along the way
- Road conditions exist in both files (first said to be current only).
- The merge matched column names only, but converted answers (such as injury labels) by
  meaning.
- Property-damage reporting did not start in 2023 (a search summary said so).
- The third amendment can leave out some injury crashes, not only no-injury ones.

### Official guidelines; paper turned into the course report
- The student pasted the [official guidelines](course_guidelines.md) and asked for a
  report, not a paper. `paper/` became `report/` (build: `src/report.py`), restructured to
  Abstract, Introduction, Methods, Results, Conclusion, following steps A-G. Mentions of
  `paper/` above are history.
- Found in the guidelines: dataset link approval was due 15 November; submission is due
  27 December; if a dataset has no missing values, 5-10% must be created; Turnitin
  similarity limits apply.

### Approval
- The student confirmed that the dataset was approved. The approved link, and whether
  using only the current file was discussed, are not recorded.
- The report draft and records were committed (`ef2ea7b`), merged into `master` and pushed
  with `a493c4d`.
- At the student's request, AI rewrote the report text in simpler English. Numbers and
  structure are unchanged.

### Waiting on the student
- Instructor: are 17 missing predictor values (0.08% of cells) enough, or must 5-10% be
  created?
- Decide: drop `within_odd`; how to treat weather.
