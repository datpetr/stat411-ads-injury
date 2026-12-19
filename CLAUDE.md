# STAT 411 project: injury in reported ADS crashes

Before any work in this repository, read and follow `.claude/skills/stat411-project/SKILL.md`. It says what to read first, where every file goes, how numbers and the report stay in step, and how to pull, commit and push.

Short version:
- `git pull` first; add files by name; one-line commits (`report: ...`, `step 7: ...`); push at the end; never force-push.
- `data/raw/` is read-only. Script output goes to `reports/`; report text is in `report/sections/`; `report/` is submitted, `reports/` is not.
- Use `uv run`. Every number in the report comes from `reports/tables/` and is listed in `docs/planning/numbers.md`.
- The report is at 8 pages (limit 8): every addition needs a cut. Rebuild with `uv run python src/report.py` and count pages.
- Results are associations among reported crashes, not causes or rates.
- Nothing is submitted or sent on Petr's behalf without his go-ahead.
