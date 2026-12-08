"""Step 3, C1: one variable at a time, on the data with its gaps (real and created).

Run before Within ODD and month were dropped; both are read back from the raw file (restore_dropped).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from area_groups import PREFIX, area_groups
from eda_tools import wilson, restore_dropped
from matplotlib.ticker import MaxNLocator
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
BLUE, GREY = "#4C78A8", "#BBBBBB"
RARE = 30  # a level with fewer records is "rare"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
d = restore_dropped(d)
CAT = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present", "within_odd"]
NUM = ["speed_mph", "model_year", "hour", "inc_month", "n_sv_contact", "n_cp_contact"]
NAMES = {"injury": "Injury", "crash_with": "Crash partner", "roadway_type": "Road type",
         "sv_movement": "Movement", "reporting_entity": "Company", "weather": "Weather",
         "operator_present": "Operator present", "within_odd": "Within ODD", "speed_mph": "Speed (mph)",
         "model_year": "Model year", "hour": "Hour", "inc_month": "Month",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas"}

# 1. Outcome
y = d["injury"].dropna()
yes = int((y == "yes").sum())
lo, hi = wilson(yes, len(y))
print(f"injury: yes {yes} of {len(y)} = {yes / len(y):.1%} (95% CI {lo:.1%} to {hi:.1%}); "
      f"no {len(y) - yes}; unknown {d['injury'].isna().sum()}; ratio no:yes = {(len(y) - yes) / yes:.1f}")

# 2. Categorical: levels, rare levels, dominant level
cat_rows, level_rows = [], []
for c in CAT:
    v = d[c]
    counts = v.value_counts()
    for level, n in counts.items():
        level_rows.append({"variable": c, "level": level, "records": n, "pct_of_known": 100 * n / v.notna().sum(),
                           "rare": n < RARE})
    cat_rows.append({"variable": c, "known": v.notna().sum(), "missing": v.isna().sum(),
                     "missing_pct": 100 * v.isna().mean(), "levels": len(counts),
                     "top_level": counts.index[0], "top_pct": 100 * counts.iloc[0] / v.notna().sum(),
                     "rare_levels": int((counts < RARE).sum()), "records_in_rare": int(counts[counts < RARE].sum())})
cat = pd.DataFrame(cat_rows).round(1)
print("\n" + cat.to_string(index=False))
pd.DataFrame(level_rows).round(2).to_csv(TABLES / "c1_levels.csv", index=False)
cat.to_csv(TABLES / "c1_categorical.csv", index=False)

# 3. Numeric: centre, spread, shape, zeros, outliers (IQR rule)
num_rows = []
for c in NUM:
    v = d[c].dropna().astype(float)
    q1, q3 = v.quantile([0.25, 0.75])
    iqr = q3 - q1
    out = ((v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)).sum()
    num_rows.append({"variable": c, "known": len(v), "missing": d[c].isna().sum(), "mean": v.mean(), "sd": v.std(),
                     "min": v.min(), "q1": q1, "median": v.median(), "q3": q3, "max": v.max(),
                     "skew": stats.skew(v), "kurtosis": stats.kurtosis(v), "zero_pct": 100 * (v == 0).mean(),
                     "distinct": v.nunique(), "iqr_outliers": int(out)})
num = pd.DataFrame(num_rows).round(2)
print("\n" + num.to_string(index=False))
num.to_csv(TABLES / "c1_numeric.csv", index=False)
print("\nspeed above 0:", d["speed_mph"].gt(0).sum(), "records; median",
      d.loc[d["speed_mph"] > 0, "speed_mph"].median(), "| model year 2024 share",
      round((d["model_year"] == 2024).mean() / d["model_year"].notna().mean(), 3))

# 4. Figures
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "figure.titlesize": 12,  # readable when scaled down
                     "axes.spines.top": False, "axes.spines.right": False})
NOTE_SIZE = 8.5  # numbers written inside plots


OUT_FIG = FIG / "c1_univariate"  # subfolders: overview/ (grouped), variables/ (one per variable)


def save(fig, name, sub):
    (OUT_FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG / sub / f"{name}.pdf")
    fig.savefig(OUT_FIG / sub / f"{name}.png", dpi=200)


FEW = ["model_year", "n_sv_contact", "n_cp_contact"]  # few whole-number values: one bar per value
SPREAD = [c for c in NUM if c not in FEW]  # speed, hour, month


def bar_panel(ax, c):
    """Records per level: rare levels red, missing grey, count and share written."""
    counts = d[c].value_counts()
    if c in PREFIX:  # sides hit, not the number of areas
        counts = area_groups(d, c).sum()
    elif c in FEW:  # keep the numeric order of the values
        counts = counts.sort_index(ascending=True)
        counts.index = [f"{v:g}" for v in counts.index]
    counts["missing"] = d[c].isna().sum()
    colors = [GREY if lv == "missing" else (BLUE if n >= RARE else "#E45756") for lv, n in counts.items()]
    pos = np.arange(len(counts))[::-1]
    ax.barh(pos, counts.to_numpy(), color=colors)
    ax.set_yticks(pos, [str(lv) for lv in counts.index])
    for i, n in zip(pos, counts.to_numpy()):
        ax.text(n, i, f" {n} ({100 * n / len(d):.1f}%)", va="center", fontsize=NOTE_SIZE)
    ax.set_xlim(0, counts.max() * 1.45)
    ax.set_xlabel("Records")
    ax.set_title(NAMES[c] + (" (a record can have several)" if c in PREFIX else ""))


def hist_panel(ax, c):
    v = d[c].dropna().astype(float)
    if v.nunique() <= 25:  # one bar per whole number
        bins = np.arange(v.min() - 0.5, v.max() + 1.5)
    else:  # speed: 0 alone, then 5 mph wide
        bins = np.concatenate([[-0.5, 0.5], np.arange(5.5, v.max() + 5, 5)])
    ax.hist(v, bins=bins, color=BLUE, edgecolor="white")
    ax.set_xlabel(NAMES[c])
    ax.set_ylabel("Records")
    ax.set_title(f"{NAMES[c]}: histogram")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))


def box_panel(ax, c):
    """Tukey box plot, horizontal like the histogram; dots = values beyond 1.5 IQR."""
    v = d[c].dropna().astype(float)
    ax.boxplot(v, orientation="horizontal", widths=0.45, patch_artist=True,
               boxprops={"facecolor": "#A6C8E6", "linewidth": 1},
               medianprops={"color": "black", "linewidth": 1.8},
               flierprops={"marker": "o", "markersize": 4, "markerfacecolor": "none", "markeredgecolor": "black"})
    q1, med, q3 = v.quantile([0.25, 0.5, 0.75])
    n_out = int(((v < q1 - 1.5 * (q3 - q1)) | (v > q3 + 1.5 * (q3 - q1))).sum())
    ax.text(0.98, 0.97, f"median {med:g}\nQ1 {q1:g}, Q3 {q3:g}\nmin {v.min():g}, max {v.max():g}\n"
            f"{n_out} values beyond 1.5 IQR", transform=ax.transAxes, ha="right", va="top", fontsize=NOTE_SIZE)
    ax.grid(axis="x", color="#E5E5E5", lw=0.6)
    ax.set_axisbelow(True)
    ax.set_yticks([])
    ax.set_ylim(0.6, 1.7)
    ax.set_xlabel(NAMES[c])
    ax.set_title(f"{NAMES[c]}: box plot")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))


def qq_panel(ax, c):
    stats.probplot(d[c].dropna().astype(float), plot=ax)
    ax.get_lines()[0].set_markersize(2)
    ax.set_title(f"{NAMES[c]}: normal Q-Q plot")
    ax.set_xlabel("Normal quantiles")
    ax.set_ylabel(NAMES[c])


# One figure per variable
for c in ["injury"] + CAT + FEW:
    fig, ax = plt.subplots(figsize=(7, 1.6 + 0.38 * (d[c].nunique() + 1)))
    bar_panel(ax, c)
    ax.set_ylabel(NAMES[c])
    ax.set_title(f"{NAMES[c]}: records per {'side hit' if c in PREFIX else 'level'}\n(red: fewer than {RARE} records; grey: missing)")
    fig.tight_layout()
    save(fig, c, "variables")
    plt.close(fig)
for c in SPREAD:
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    for ax, panel in zip(axes, [hist_panel, box_panel, qq_panel]):
        panel(ax, c)
    fig.suptitle(f"{NAMES[c]} (known {d[c].notna().sum()}, missing {d[c].isna().sum()})")
    fig.tight_layout()
    save(fig, c, "variables")
    plt.close(fig)

# Overview figures: grouped by meaning, never mixing categorical and numeric scales
NOTE = f"red: fewer than {RARE} records; grey: missing"
GROUPS_CAT = {"cat_crash": ("Categorical: the outcome and the crash situation",
                            ["injury", "crash_with", "roadway_type", "sv_movement", "weather"]),
              "cat_vehicle": ("Categorical: company, operator and design domain",
                                 ["reporting_entity", "operator_present", "within_odd"])}
for name, (title, cols) in GROUPS_CAT.items():
    heights = [d[c].nunique() + 2 for c in cols]
    fig, axes = plt.subplots(len(cols), 1, figsize=(7.5, 0.34 * sum(heights) + 0.9 * len(cols)),
                             gridspec_kw={"height_ratios": heights})
    for ax, c in zip(axes, cols):
        bar_panel(ax, c)
    fig.suptitle(f"{title}\n({NOTE})")
    fig.tight_layout(rect=(0, 0, 1, 0.97))  # room for the overall title
    save(fig, name, "overview")
    plt.close(fig)

fig, axes = plt.subplots(2, 2, figsize=(12, 8))  # time: hour, month
for row, c in enumerate(["hour", "inc_month"]):
    hist_panel(axes[row, 0], c)
    box_panel(axes[row, 1], c)
fig.suptitle("Numerical: time of the crash")
fig.tight_layout()
save(fig, "num_time", "overview")
plt.close(fig)

fig = plt.figure(figsize=(12, 12))  # crash and vehicle: speed, contact areas, model year
grid = fig.add_gridspec(3, 2, height_ratios=[1.2, 1, 1.4])
hist_panel(fig.add_subplot(grid[0, 0]), "speed_mph")
box_panel(fig.add_subplot(grid[0, 1]), "speed_mph")
bar_panel(fig.add_subplot(grid[1, 0]), "n_sv_contact")
bar_panel(fig.add_subplot(grid[1, 1]), "n_cp_contact")
bar_panel(fig.add_subplot(grid[2, :]), "model_year")
fig.suptitle(f"Numerical: the crash (speed, contact areas) and the vehicle (model year)\n"
             f"(contact areas: one bar per side hit; model year: one per value; {NOTE})")
fig.tight_layout()
save(fig, "num_crash_vehicle", "overview")
plt.close(fig)
