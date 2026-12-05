"""Step 4f: before against after imputation (guideline B), and the main EDA measures rerun on the imputed data.

Before = known values of the gaps file; after = the full column of each imputed set (known + filled).
Numbers over the 20 sets: the median of the per-set values.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "step4_imputation"
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10,
                     "axes.titlesize": 11, "figure.titlesize": 12})
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
NAMES = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "ADS movement",
         "reporting_entity": "Company", "weather": "Weather", "operator_present": "Operator present",
         "speed_mph": "Speed (mph)", "model_year": "Model year", "hour": "Hour",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas"}
BLUE, ORANGE = "#1f77b4", "#ff7f0e"
GROUPS = {"roadway_type": ["street", "intersection", "parking lot"],  # rare levels joined, as in the EDA
          "sv_movement": ["stopped", "proceeding straight", "parked"],
          "reporting_entity": ["waymo llc", "zoox, inc."], "weather": ["clear", "cloudy", "partly cloudy"]}

gaps = pd.read_csv(DATA / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
sets = [g.reset_index(drop=True) for _, g in
        pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""]).groupby("imp")]


def grouped(s: pd.Series, c: str) -> pd.Series:
    return s.where(s.isin(GROUPS[c]) | s.isna(), "other") if c in GROUPS else s


def cramers_v(x, y) -> float:
    t = pd.crosstab(x, y)
    return np.sqrt(stats.chi2_contingency(t, correction=False)[0] / t.values.sum() / (min(t.shape) - 1))


def eta(cat, num) -> float:
    num = num.astype(float)
    groups = [num[cat == lv] for lv in cat.dropna().unique()]
    return np.sqrt(sum(len(g) * (g.mean() - num.mean()) ** 2 for g in groups) / ((num - num.mean()) ** 2).sum())


# 1. Distribution of every predictor before and after
rows = []
for c in CATS:
    before = grouped(gaps[c].dropna(), c).value_counts(normalize=True)
    after = pd.concat([grouped(s[c], c).value_counts(normalize=True) for s in sets], axis=1).median(axis=1)
    diff = (after.reindex(before.index, fill_value=0) - before) * 100
    ps = [stats.chi2_contingency(pd.crosstab(np.r_[np.zeros(gaps[c].notna().sum()), np.ones(len(s))],
                                             np.r_[grouped(gaps[c].dropna(), c), grouped(s[c], c)]))[1] for s in sets]
    for lv in before.index:
        rows.append({"variable": NAMES[c], "level / statistic": lv, "before": round(before[lv] * 100, 2),
                     "after": round(after.get(lv, 0) * 100, 2), "change": round(diff[lv], 2), "unit": "% of records",
                     "test p (median of sets)": round(np.median(ps), 3)})
for c in NUMS:
    b = gaps[c].dropna().astype(float)
    stat = lambda v: {"mean": v.mean(), "SD": v.std(), "median": v.median(), "Q1": v.quantile(0.25),
                      "Q3": v.quantile(0.75), "skewness": stats.skew(v), "share of zeros (%)": (v == 0).mean() * 100}
    sb = stat(b)
    sa = pd.DataFrame([stat(s[c].astype(float)) for s in sets]).median()
    p = np.median([stats.ks_2samp(b, s[c].astype(float)).pvalue for s in sets])
    for k in sb:
        rows.append({"variable": NAMES[c], "level / statistic": k, "before": round(sb[k], 3), "after": round(sa[k], 3),
                     "change": round(sa[k] - sb[k], 3), "unit": "value", "test p (median of sets)": round(p, 3)})
dist = pd.DataFrame(rows)
dist.to_csv(TABLES / "4f_before_after.csv", index=False)

# Figure A: categories, share before and after
fig, axes = plt.subplots(2, 3, figsize=(14, 8.5))
for ax, c in zip(axes.flat, CATS):
    t = dist[dist.variable == NAMES[c]]
    x = np.arange(len(t))
    ax.bar(x - 0.2, t.before, 0.4, color=BLUE, label="before (known values)")
    ax.bar(x + 0.2, t.after, 0.4, color=ORANGE, label="after imputation")
    ax.set_xticks(x, [str(s)[:20] for s in t["level / statistic"]], rotation=35, ha="right")
    ax.set_ylabel("% of records")
    ax.set_title(f"{NAMES[c]} (largest change {t.change.abs().max():.2f} points)")
axes.flat[0].legend(fontsize=8.5)
fig.suptitle("Categorical predictors before and after imputation (after: median of 20 imputed sets)")
fig.tight_layout()
fig.savefig(FIG / "4f_before_after_categorical.png", dpi=150)
plt.close(fig)

# Figure B: numbers, histogram (or one bar per value) beside a box plot, before and after (imputed set 1)
fig, axes = plt.subplots(len(NUMS), 2, figsize=(12, 15), gridspec_kw={"width_ratios": [3, 1]})
for (ha, ba), c in zip(axes, NUMS):
    b, a = gaps[c].dropna().astype(float), sets[0][c].astype(float)
    if c == "speed_mph":
        bins = np.arange(0, max(b.max(), a.max()) + 5, 5)
        ha.hist([b, a], bins, density=True, color=[BLUE, ORANGE], label=["before", "after"])
        ha.set_ylabel("density")
    else:
        vals = np.sort(np.union1d(b.unique(), a.unique()))
        ha.bar(vals - 0.2, b.value_counts(normalize=True).reindex(vals, fill_value=0), 0.4, color=BLUE, label="before")
        ha.bar(vals + 0.2, a.value_counts(normalize=True).reindex(vals, fill_value=0), 0.4, color=ORANGE, label="after")
        ha.set_ylabel("share")
        ha.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ba.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ha.set_xlabel(NAMES[c])
    t = dist[(dist.variable == NAMES[c])].set_index("level / statistic")
    ha.set_title(f"{NAMES[c]}: mean {t.loc['mean', 'before']:.2f} -> {t.loc['mean', 'after']:.2f}, "
                 f"SD {t.loc['SD', 'before']:.2f} -> {t.loc['SD', 'after']:.2f} (KS p = {t.iloc[0]['test p (median of sets)']:.2f})")
    ha.legend(fontsize=8.5)
    bp = ba.boxplot([b, a], tick_labels=["before", "after"], widths=0.5, patch_artist=True)
    for patch, col in zip(bp["boxes"], [BLUE, ORANGE]):
        patch.set_facecolor(col)
        patch.set_alpha(0.6)
    ba.set_ylabel(NAMES[c])
fig.suptitle("Numeric predictors before and after imputation (after: imputed set 1)")
fig.tight_layout()
fig.savefig(FIG / "4f_before_after_numeric.png", dpi=150)
plt.close(fig)

# 2. EDA rerun: links with injury and between predictors, before (known pairs) and after (known injury)
links = []
pairs = [(c, "injury") for c in CATS + NUMS] + [("reporting_entity", "operator_present"), ("crash_with", "n_cp_contact"),
         ("sv_movement", "speed_mph"), ("roadway_type", "speed_mph"), ("reporting_entity", "model_year"),
         ("reporting_entity", "n_sv_contact"), ("crash_with", "roadway_type")]


def measure(d: pd.DataFrame, x: str, y: str):
    d = d[[x, y]].dropna()
    xs = grouped(d[x], x)
    if y == "injury" and x in NUMS:
        return "point-biserial r", stats.pointbiserialr((d[y] == "yes").astype(float), d[x].astype(float))[0]
    if y in NUMS:
        return "eta", eta(xs, d[y])
    return "Cramer's V", cramers_v(xs, grouped(d[y], y))


for x, y in pairs:
    name, before = measure(gaps, x, y)
    after = np.median([measure(s[~s.injury_imputed], x, y)[1] for s in sets])
    links.append({"pair": f"{NAMES[x]} - {NAMES.get(y, 'Injury')}", "measure": name, "before": round(before, 3),
                  "after": round(after, 3), "change": round(after - before, 3)})
links = pd.DataFrame(links)
links.to_csv(TABLES / "4f_associations_before_after.csv", index=False)

# Injury share per level of the crash partner and road type (main EDA result)
share = []
for c in ["crash_with", "roadway_type"]:
    b = gaps.dropna(subset=[c, "injury"]).assign(g=lambda d: grouped(d[c], c)).groupby("g").injury.apply(lambda s: (s == "yes").mean())
    a = pd.concat([s[~s.injury_imputed].assign(g=lambda d: grouped(d[c], c)).groupby("g").injury.apply(
        lambda s: (s == "yes").mean()) for s in sets], axis=1).median(axis=1)
    for lv in b.index:
        share.append({"variable": NAMES[c], "level": lv, "injured before (%)": round(b[lv] * 100, 1),
                      "injured after (%)": round(a[lv] * 100, 1)})
pd.DataFrame(share).to_csv(TABLES / "4f_injury_share_before_after.csv", index=False)

with pd.option_context("display.width", 200, "display.max_rows", 200):
    print(dist.to_string(index=False), "\n")
    print(links.to_string(index=False), "\n")
    print(pd.DataFrame(share).to_string(index=False))
