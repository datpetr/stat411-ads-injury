"""Report figures for step C: distributions, correlations with a scatter plot, and a mosaic plot.

All three are one column wide and use the data before imputation (with its gaps).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures"
BLUE, ORANGE = "#1f77b4", "#ff7f0e"
plt.rcParams.update({"font.size": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.labelsize": 7.5,
                     "axes.titlesize": 8, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False})

d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"])
rng = np.random.default_rng(411)

# ---------------------------------------------------------------- distributions
fig, axes = plt.subplots(2, 2, figsize=(3.5, 3.0))
a, b, c, e = axes.ravel()
a.hist(d.speed_mph.dropna(), bins=np.arange(0, 71, 5), color=BLUE)
a.set(title="a) Speed (mph)", ylabel="records")

groups = [k.loc[k.injury == g, "speed_mph"].dropna() for g in ("no", "yes")]
for x, (values, colour) in enumerate(zip(groups, (BLUE, ORANGE)), start=1):
    b.scatter(x + rng.uniform(-0.22, 0.22, len(values)), values, s=2, alpha=0.25, color=colour, linewidths=0)
b.boxplot(groups, widths=0.55, showfliers=False, medianprops={"color": "black"})
b.set_xticks([1, 2], ["no injury", "injury"])
b.set_title("b) Speed by injury")

year = d.model_year.dropna()
bands = pd.cut(year, [0, 2021, 2023, 2024, 2025, 3000], labels=["≤21", "22-23", "24", "25", "26+"])
share = bands.value_counts(sort=False)
c.bar(share.index.astype(str), share.values, color=BLUE)
c.set(title="c) Model year (20..)", ylabel="records")
c.tick_params(axis="x", labelrotation=40)

e.hist(d.hour.dropna(), bins=np.arange(0, 25), color=BLUE)
e.set(title="d) Hour of the crash")
e.set_xticks([0, 6, 12, 18, 24])
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "r_distributions.pdf")

# ---------------------------------------------------------------- correlation matrix and scatter plot
num = {"speed_mph": "Speed", "model_year": "Model year", "hour": "Hour",
       "n_sv_contact": "ADS areas", "n_cp_contact": "Partner areas"}
r = d[list(num)].corr(method="spearman")
fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 4.1), gridspec_kw={"height_ratios": [1.35, 1]})
a.imshow(r, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
for i in range(len(num)):
    for j in range(len(num)):
        a.text(j, i, f"{r.iat[i, j]:.2f}", ha="center", va="center", color="white" if i == j else "black")
a.set_xticks(range(len(num)), num.values(), rotation=25, ha="right")
a.set_yticks(range(len(num)), num.values())
a.set_title("a) Spearman correlation")
for g, colour, label in (("no", BLUE, "no injury"), ("yes", ORANGE, "injury")):
    s = k[k.injury == g]
    b.scatter(s.model_year + rng.uniform(-0.25, 0.25, len(s)), s.speed_mph + rng.uniform(-0.6, 0.6, len(s)),
              s=3, alpha=0.5, color=colour, label=label, linewidths=0)
b.set(title="b) Speed against model year", xlabel="model year", ylabel="speed (mph)")
b.legend(frameon=False, markerscale=2, loc="upper left")
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "r_correlation.pdf", dpi=300)

# ---------------------------------------------------------------- mosaic: crash partner and injury
t = pd.crosstab(k.crash_with, k.injury)
t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
short = {"light vehicle": "Light vehicle", "heavy vehicle": "Heavy vehicle", "other/unknown": "Other/unknown",
         "fixed object/animal": "Fixed object", "vulnerable road user": "Vulnerable user"}
fig, ax = plt.subplots(figsize=(3.5, 2.6))
left, total, gap = 0.0, t.values.sum(), 0.008
centres, labels = [], []
for level, row in t.iterrows():
    width, rate = row.sum() / total, row["yes"] / row.sum()
    ax.add_patch(Rectangle((left, 0), width, 1 - rate, color=BLUE))
    ax.add_patch(Rectangle((left, 1 - rate), width, rate, color=ORANGE))
    centres.append(left + width / 2)
    labels.append(f"{short.get(level, level)} {100 * rate:.0f}%")
    left += width + gap
ax.set_xlim(0, left)
ax.set_ylim(0, 1)
# narrow columns sit close together, so their labels are spread out and joined by a line
places = np.array(centres)
for i in range(1, len(places)):
    places[i] = max(places[i], places[i - 1] + 0.085)
places -= max(places[-1] - (left - 0.02), 0) * np.linspace(0, 1, len(places))
for x, place, label in zip(centres, places, labels):
    ax.annotate(label, (x, 0), (place, -0.07), textcoords="data", rotation=40, ha="right", va="top",
                arrowprops={"arrowstyle": "-", "linewidth": 0.4}, annotation_clip=False)
ax.set_xticks([])
ax.set_ylabel("share of records (orange: injury)")
fig.subplots_adjust(left=0.13, right=0.99, top=0.98, bottom=0.34)
fig.savefig(OUT / "r_mosaic.pdf")
print("wrote r_distributions.pdf, r_correlation.pdf, r_mosaic.pdf to", OUT)
