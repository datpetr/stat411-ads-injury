"""Interactive menu for the project scripts: uv run python manage.py"""

import curses
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# (command after "uv", description), in the order they have to run
STEPS = [
    ("sync", "install dependencies"),
    ("src/01_build_clean.py", "main table (current)"),
    ("src/01_build_clean.py --source archive", "archive table, for later"),
    ("src/02_tidy_checks.py", "duplicates, contradictions"),
    ("src/03_missingness.py", "missing values and why"),
    ("src/04_eda.py", "exploratory analysis"),
    ("src/05_imputation.py", "fill in missing predictors"),
    ("src/06_numeric_imputation_test.py", "optional: PMM and others on numeric variables"),
    ("src/07_assumptions.py", "assumption checks for step D"),
    ("src/08_confirmatory.py", "confirmatory tests"),
    ("src/09_bootstrap_transform.py", "check: can a transformation make the data normal"),
    ("src/10_simpson.py", "Simpson's paradox check"),
    ("src/11_robustness.py", "follow-ups, sensitivity reruns, power"),
    ("src/12_replication.py", "the 12 main tests on the archive file (needs its table)"),
    ("src/13_interactions.py", "interactions: size and direction in subgroups"),
    ("src/14_features.py", "step E: split, new features, EDA on them"),
    ("src/15_selection.py", "filter, wrapper, embedded selection; nested CV"),
    ("src/16_dimension_reduction.py", "PCA, t-SNE, UMAP with tuning"),
    ("src/17_more_reduction.py", "FAMD, LDA, kernel PCA in nested CV (about 10 min)"),
    ("src/18_logistic.py", "step F: base logistic regression and its assumptions"),
    ("src/19_penalized.py", "Ridge, Lasso, Elastic Net on the training set"),
    ("src/20_balancing.py", "24 models x versions in nested CV (about 25 min)"),
    ("src/21_evaluation.py", "step G: final fits, test set once, archive check"),
    ("src/22_not_engaged.py", "models without the 51 verified-not-engaged records"),
    ("src/report.py", "report/build/report.pdf"),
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
