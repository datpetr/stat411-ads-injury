"""Step 3, C1: one variable at a time, on the data with its gaps (real and created)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from eda_tools import wilson
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
BLUE, GREY = "#4C78A8", "#BBBBBB"
RARE = 30  # a level with fewer records is "rare"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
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
plt.rcParams.update({"font.size": 7, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)


fig, axes = plt.subplots(2, 4, figsize=(9, 5.2))
for ax, c in zip(axes.flat, ["injury"] + CAT):
    counts = d[c].value_counts()
    if len(counts) > 8:  # company, movement: largest 7, rest together
        counts = pd.concat([counts.iloc[:7], pd.Series({f"{len(counts) - 7} others": counts.iloc[7:].sum()})])
    counts["missing"] = d[c].isna().sum()
    colors = [GREY if lv == "missing" else (BLUE if n >= RARE or "others" in str(lv) else "#E45756")
              for lv, n in counts.items()]
    ax.barh(range(len(counts))[::-1], counts.to_numpy(), color=colors)
    ax.set_yticks(range(len(counts))[::-1], [str(lv)[:22] for lv in counts.index], fontsize=6)
    for i, n in zip(range(len(counts))[::-1], counts.to_numpy()):
        ax.text(n, i, f" {n}", va="center", fontsize=5.5)
    ax.set_title(NAMES[c], fontsize=8)
    ax.set_xlim(0, counts.max() * 1.25)
fig.suptitle(f"Records per level (red: fewer than {RARE}; grey: missing)", fontsize=8)
fig.tight_layout()
save(fig, "c1_categorical")

fig, axes = plt.subplots(2, 6, figsize=(9, 3.6), gridspec_kw={"height_ratios": [3, 1]}, sharex="col")
rng = np.random.default_rng(411)
for j, c in enumerate(NUM):
    v = d[c].dropna().astype(float)
    bins = np.arange(v.min() - 0.5, v.max() + 1.5) if v.nunique() <= 25 else 30
    axes[0, j].hist(v, bins=bins, color=BLUE)
    axes[0, j].set_title(f"{NAMES[c]}\n(missing {d[c].isna().sum()})", fontsize=7)
    axes[1, j].boxplot(v, orientation="horizontal", widths=0.6, showfliers=False)
    axes[1, j].scatter(v, 1 + rng.uniform(-0.25, 0.25, len(v)), s=1, alpha=0.15, color=BLUE)
    axes[1, j].set_yticks([])
axes[0, 0].set_ylabel("Records")
fig.tight_layout()
save(fig, "c1_numeric")

fig, axes = plt.subplots(1, 6, figsize=(9, 1.9))
for ax, c in zip(axes, NUM):
    stats.probplot(d[c].dropna().astype(float), plot=ax)
    ax.set_title(NAMES[c], fontsize=7)
    ax.set_xlabel("Normal quantiles", fontsize=6)
    ax.set_ylabel("")
    ax.get_lines()[0].set_markersize(2)
fig.tight_layout()
save(fig, "c1_qq")
