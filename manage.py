"""Interactive menu for the project scripts: uv run python manage.py"""

import curses
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# (command after "uv", description), in the order they have to run
STEPS = [
    ("sync", "install dependencies"),
    ("src/01_build_clean.py", "build the main table"),
    ("src/01_build_clean.py --source archive", "build the archive table"),
    ("src/02_tidy_checks.py", "duplicates, contradictions"),
    ("src/02b_create_gaps.py", "create random gaps up to 7% per predictor"),
    ("src/eda_c1_univariate.py", "EDA: one variable at a time"),
    ("src/eda_c2_vs_injury.py", "EDA: each predictor against injury"),
    ("src/eda_c3_predictors.py", "EDA: predictors against each other"),
    ("src/eda_c4_missingness.py", "EDA: missing values"),
    ("src/step4a_little_test.py", "Little's MCAR test"),
    ("src/step4b_mice.py", "MICE imputation, 20 sets"),
    ("src/step4c_diagnostics.py", "imputation diagnostics"),
    ("src/step4d_sensitivity.py", "MAR against MNAR"),
    ("src/step4e_final_imputed.py", "write the final imputed table"),
    ("src/step4f_before_after.py", "distributions before and after"),
    ("src/step4g_filled_cells.py", "list every filled cell"),
    ("src/report_figures.py", "report figures: EDA trends, sensitivity"),
    ("src/report_eda_figures.py", "report figures: distributions, correlation, mosaic"),
    ("src/step5a_assumptions.py", "assumption checks for the tests"),
    ("src/step5a2_clt_transforms.py", "central limit theorem, transforms"),
    ("src/step5b_tests.py", "confirmatory tests"),
    ("src/step5c_confounding.py", "Simpson's paradox, confounding"),
    ("src/step5c_archive.py", "replication on the archive file"),
    ("src/step5c_robust.py", "robustness and power"),
    ("src/step5d_figure.py", "replication figure"),
    ("src/step6a_split_impute.py", "train/test split, imputation"),
    ("src/step6b_features_eda.py", "new features and their EDA"),
    ("src/step6c_scaling.py", "scaling"),
    ("src/step6d_selection.py", "filter and wrapper selection"),
    ("src/step6c2_age_scaling.py", "three scales for vehicle age"),
    ("src/step6c3_scaling_plan.py", "scaling rule per column"),
    ("src/step6g_selection_figures.py", "selection figures"),
    ("src/step6h_boruta.py", "Boruta check"),
    ("src/step6i_dimension_reduction.py", "PCA, FAMD, LDA, t-SNE, UMAP"),
    ("src/step7a_setup.py", "folds and leakage checks"),
    ("src/step7b_logistic.py", "logistic regression"),
    ("src/step7b2_assumptions.py", "logistic assumptions, Firth fit"),
    ("src/step7b3_tests.py", "coefficient and goodness-of-fit tests"),
    ("src/step7b4_fit_check.py", "where the model fits"),
    ("src/step7c_penalized.py", "Ridge, Lasso, Elastic Net (about 14 min)"),
    ("src/step7d_balancing.py", "class balancing (about 10 min)"),
    ("src/step7e_choice.py", "choose the final model"),
    ("src/step8a_reduction.py", "models on PCA and FAMD components"),
    ("src/step8b_fit.py", "final fits on the training set"),
    ("src/step8c_test.py", "score the test set"),
    ("src/step8d_compare.py", "compare models on the test set"),
    ("src/step8e_interpret.py", "interpret coefficients"),
    ("src/step8f_archive.py", "score the archive file"),
    ("src/report.py", "build report/build/report.pdf"),
]

HELP = "↑/↓ move   space select   a all/none   enter run   q quit"


def command(step):
    if step == "sync":
        return ["uv", "sync"]
    return ["uv", "run", "python", *step.split()]


def label(step):
    return "uv sync" if step == "sync" else step.removeprefix("src/")


def menu(screen, cursor, selected):
    """Show the list. Return (cursor, indexes to run), or None to quit."""
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    width = max(len(label(step)) for step, _ in STEPS)
    top = 0

    while True:
        screen.erase()
        rows, cols = screen.getmaxyx()
        visible = max(rows - 3, 1)
        # scroll so that the cursor stays on screen
        top = min(max(top, cursor - visible + 1), cursor)

        def put(y, text, style=curses.A_NORMAL):
            if y < rows:
                try:
                    screen.addnstr(y, 0, text, cols - 1, style)
                except curses.error:
                    pass

        put(0, HELP, curses.A_BOLD)
        for y, i in enumerate(range(top, min(top + visible, len(STEPS))), start=2):
            step, text = STEPS[i]
            pointer = ">" if i == cursor else " "
            mark = "x" if i in selected else " "
            style = curses.A_REVERSE if i == cursor else curses.A_NORMAL
            put(y, f"{pointer} [{mark}] {label(step):<{width}}  {text}", style)
        put(rows - 1, f"{len(selected)} selected" if selected else "enter runs the highlighted line")

        key = screen.getch()
        if key in (curses.KEY_UP, ord("k")):
            cursor = (cursor - 1) % len(STEPS)
        elif key in (curses.KEY_DOWN, ord("j")):
            cursor = (cursor + 1) % len(STEPS)
        elif key == curses.KEY_HOME:
            cursor = 0
        elif key == curses.KEY_END:
            cursor = len(STEPS) - 1
        elif key == ord(" "):
            selected ^= {cursor}
            cursor = min(cursor + 1, len(STEPS) - 1)
        elif key == ord("a"):
            if len(selected) == len(STEPS):
                selected.clear()
            else:
                selected.update(range(len(STEPS)))
        elif key in (curses.KEY_ENTER, 10, 13):
            return cursor, sorted(selected) or [cursor]
        elif key in (ord("q"), 27):
            return None


def run(indexes):
    """Run the chosen steps in order; stop at the first failure."""
    for number, i in enumerate(indexes, start=1):
        cmd = command(STEPS[i][0])
        print(f"\n=== [{number}/{len(indexes)}] {' '.join(cmd)}", flush=True)
        start = time.time()
        code = subprocess.run(cmd, cwd=ROOT).returncode
        if code != 0:
            print(f"\nFAILED (exit code {code}). Remaining steps were not run.")
            return
        print(f"=== done in {time.time() - start:.0f} s")
    print("\nAll selected steps finished.")


def main():
    cursor, selected = 0, set()
    try:
        while True:
            choice = curses.wrapper(menu, cursor, selected)
            if choice is None:
                return
            cursor, indexes = choice
            try:
                run(indexes)
            except KeyboardInterrupt:
                print("\nStopped.")
            selected.clear()
            input("\nPress Enter to return to the menu (Ctrl+C to quit)... ")
    except (KeyboardInterrupt, EOFError):
        print()


if __name__ == "__main__":
    main()
