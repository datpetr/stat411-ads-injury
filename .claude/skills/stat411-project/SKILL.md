---
name: stat411-project
description: Rules for the STAT 411 term project (injury in reported ADS crashes, Petr, solo). Use for ANY work in this repository - editing the report, rerunning a script, changing a table or figure, updating a number, writing the work log, or pulling and pushing with git. It says what to read first, where every file goes and how to keep the report, numbers and code in step.
---

# STAT 411 project rules (injury in reported ADS crashes)

Petr owns the project. Every assistant (Claude Code, Codex) follows this file. If a rule here conflicts with what you were asked, say so before acting. A change of method or scope goes in `docs/work_log.md` with the reason, and Petr decides.

The analysis is finished and the report is built at 8 pages. Most work now is fixes and checks, so change as little as possible.

## 0. Before you do anything

1. `git pull`.
2. Read, in this order: `docs/README.md` (map of the files), `docs/todo.md` (what is open), the last entries of `docs/work_log.md`, `docs/planning/report_requirements.md` (checklist), and the conclusion file of the step you touch (`docs/conclusions/step_*.md`).
3. Tell Petr in a few lines what exists, what is open and what you will touch.
4. At the end: add an entry to `docs/work_log.md`, update `docs/todo.md`, commit and push (section 6).

## 1. Where every file goes

| What | Where | Rule |
|---|---|---|
| Raw data (both NHTSA files) | `data/raw/` | Never edit. |
| Built tables | `data/processed/` | Written only by the scripts (`src/01_build_clean.py` and the step scripts). |
| Main analysis scripts | `src/` | Run with `uv run python src/<name>.py`. Order is in `README.md` (Run). |
| Current-against-archive checks | `src/comparison/`, output in `reports/comparison/` | Only for the file comparison. |
| Tables from scripts | `reports/tables/` | Script output; never edit by hand. |
| Figures from scripts | `reports/figures/` | Script output. |
| Step notebooks | `notebooks/` | Show each step with its results; keep the numbered names. |
| Report text | `report/sections/*.md`, order in `report/structure.md` | Edit here, then rebuild. |
| Built report | `report/build/report.pdf` | Only the PDF is committed (`.gitignore`). |
| Source of every number | `docs/planning/numbers.md` | Update when a number in the report changes. |
| Conclusions per step | `docs/conclusions/step_*.md` | Decisions and oral-exam questions. |
| Plans per step | `docs/planning/step_*_plan.md` | Written before a run; do not rewrite history. |
| Official requirements | `docs/course_guidelines.md` | The main reference. Do not change. |
| What was done | `docs/work_log.md` | Newest day at the bottom. |

Two folders look alike: `report/` is what is submitted; `reports/` holds script output.
The numbered scripts `src/03_*.py` to `src/22_*.py` are an earlier version without the created gaps; the report does not come from them and `src/05_imputation.py` overwrites the imputed table. Do not run them.

Do not create new top-level folders. Do not commit `.venv`, `__pycache__`, `.ipynb_checkpoints`, `.claude/settings.local.json`, the fitted model file or LaTeX build files.

## 2. Rules for the analysis and the report

- **Current file only.** The main analysis uses the current NHTSA file. The archive file is for the replication check only (decision of 26 November 2026).
- **Results are associations among reported crashes**, not causes, not crash rates, not all self-driving crashes. Keep this wording.
- **Reading tables:** `pd.read_csv(..., keep_default_na=False, na_values=[''])`; otherwise the level "None" in `operator_type` becomes missing.
- **Numbers.** Every number in the report comes from a file in `reports/tables/` or a script's output, and is listed in `docs/planning/numbers.md`. Never write a number from memory. If a number changes, change the script output, `numbers.md` and the text together.
- **Page limit 5 to 8.** The report is at 8 pages: every addition needs a cut elsewhere. Rebuild and count pages after each edit.
- **Test set** was scored once (step 8). Do not use it to choose anything.
- **Method changes** after a run need Petr's decision and a work-log entry; plans in `docs/planning/` stay as written.
- **Our own words.** The report goes through ODTUClass-Turnitin. Do not paste literature or lecture text.
- **AI use** is declared in `report/sections/ai_tools.md`; keep it true.
- **Short code.** Code Petr can explain in two minutes.

## 3. How to write results

Report text and conclusion files follow: what is seen, the numbers (test, statistic, p, effect size, CI), what it means. Define technical terms in plain words. Tables: title above; figures: caption below, as the course template does.

## 4. Routine after each analysis step

1. Run the script; keep its tables in `reports/`.
2. Add an entry to `docs/work_log.md`.
3. Update the section in `report/sections/` and `docs/planning/numbers.md`; rebuild with `uv run python src/report.py`.
4. Tick the checklist in `docs/planning/report_requirements.md`.

## 5. Environment

- `uv sync` once, then `uv run ...` for everything. Do not use pip or conda.
- Adding a package: `uv add <package>`, then tell Petr (it changes `pyproject.toml` and `uv.lock`).
- Interactive menu: `uv run python manage.py`.

## 6. Git: pull, commit, push

```
git pull
git status
git add <files by name>      # never git add -A
git commit -m "report: fix the older-vehicles sentence"
git push
```

- Commit message starts with an area (`report:`, `step 7:`, `docs:`, `infra:`); present tense, one line.
- Branch is `master`. Small commits; push at the end of each session.
- Never `git push --force`, `git reset --hard`, or rewrite history. On a merge conflict stop and ask Petr.
- Commit before and after an assistant task so it can be undone.
- If the assistant cannot reach GitHub, say so and give Petr the exact push command.

## 7. Using an assistant

- Give it the file or section to change and name the files it may edit. Nothing else.
- It follows this file, never invents a number, and reruns the script for each one.
- Nothing is sent, uploaded or submitted on Petr's behalf without his go-ahead.

## 8. Course requirements

- Report 5 to 8 pages, article format, built from `report/sections/` with `report/template.latex`.
- Deadline **27 December 2026, 11:59 p.m.**, upload to ODTUClass-Turnitin by Petr.
- Subsections of Methods and Results follow steps A to G of `docs/course_guidelines.md`.

## 9. Status

All steps A to G are done and the report is built at 8 pages (see the Status table in `README.md`). Open items are in `docs/todo.md`.
