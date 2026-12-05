"""Step C: exploratory analysis of the current clean table, before any imputation."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from eda_tools import chi_square_report, cramers_v_matrix, odds_ratios, wilson
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
BLUE, ORANGE = "#4C78A8", "#F58518"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()  # EDA of the outcome uses known injury only
k["y"] = (k["injury"] == "yes").astype(int)

NUM = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
CAT = {"crash_with": "light vehicle", "roadway_type": "street", "sv_movement": "proceeding straight",
       "weather": "clear", "operator_present": "no"}

# 1. Univariate: numeric summaries, overall and by injury
rows = []
for c in NUM:
    for label, g in [("all", k), ("no injury", k[k.y == 0]), ("injury", k[k.y == 1])]:
        q = g[c].quantile([0.25, 0.5, 0.75])
        rows.append({"variable": c, "group": label, "n": len(g), "mean": g[c].mean(),
                     "sd": g[c].std(), "min": g[c].min(), "q1": q[0.25], "median": q[0.5],
                     "q3": q[0.75], "max": g[c].max(), "skew": g[c].skew()})
pd.DataFrame(rows).round(3).to_csv(TABLES / "04_numeric_summary.csv", index=False)
print("zero share: speed", round((k.speed_mph == 0).mean(), 3),
      "| n_cp_contact", round((k.n_cp_contact == 0).mean(), 3))

# Facts quoted in the report
hours = k["hour"].value_counts().sort_index()
no_partner = k[k["n_cp_contact"] == 0]
others = k[k["n_cp_contact"] > 0]
facts = {
    "model_year_2024_or_later_share": (k["model_year"] >= 2024).mean(),
    "fewest_records_hour": hours.idxmin(), "fewest_records_count": hours.min(),
    "most_records_hour": hours.idxmax(), "most_records_count": hours.max(),
    "no_partner_contact_records": len(no_partner),
    "no_partner_contact_object_or_unknown_share":
        no_partner["crash_with"].isin(["fixed object/animal", "other/unknown"]).mean(),
    "mean_speed_no_partner_contact": no_partner["speed_mph"].mean(),
    "mean_speed_other_records": others["speed_mph"].mean(),
    "median_speed_no_partner_contact": no_partner["speed_mph"].median(),
    "median_speed_other_records": others["speed_mph"].median(),
    "moving_records": (k["speed_mph"] > 0).sum(),
    "median_speed_moving_no_injury": k.loc[(k["speed_mph"] > 0) & (k["y"] == 0), "speed_mph"].median(),
    "median_speed_moving_injury": k.loc[(k["speed_mph"] > 0) & (k["y"] == 1), "speed_mph"].median(),
    "light_vehicle_records": (k["crash_with"] == "light vehicle").sum(),
    "light_vehicle_ads_2plus_records": ((k["crash_with"] == "light vehicle") & (k["n_sv_contact"] >= 2)).sum(),
    "light_vehicle_ads_2plus_injury_rate":
        k.loc[(k["crash_with"] == "light vehicle") & (k["n_sv_contact"] >= 2), "y"].mean(),
    "light_vehicle_ads_0to1_injury_rate":
        k.loc[(k["crash_with"] == "light vehicle") & (k["n_sv_contact"] < 2), "y"].mean(),
    "light_vehicle_partner_2plus_records": ((k["crash_with"] == "light vehicle") & (k["n_cp_contact"] >= 2)).sum(),
    "light_vehicle_partner_2plus_injury_rate":
        k.loc[(k["crash_with"] == "light vehicle") & (k["n_cp_contact"] >= 2), "y"].mean(),
    "light_vehicle_partner_0to1_injury_rate":
        k.loc[(k["crash_with"] == "light vehicle") & (k["n_cp_contact"] < 2), "y"].mean(),
    "waymo_share_all_records": (d["reporting_entity"] == "waymo llc").mean(),
    "operator_none_share_all_records": (d["operator_present"] == "no").mean(),
    "light_vehicle_share_all_records": (d["crash_with"] == "light vehicle").mean(),
    "street_share_all_records": (d["roadway_type"] == "street").mean(),
}
pd.Series(facts).round(6).to_csv(TABLES / "04_facts.csv", header=["value"], index_label="fact")
print(pd.Series(facts).round(3).to_string())

# 2. Categorical against injury: chi-square, Cramer's V, odds ratios
tests, ors, rates = [], [], []
for c, ref in CAT.items():
    x = k[c].dropna()
    r = chi_square_report(x, k.loc[x.index, "y"], SEED)
    tests.append({"variable": c, **r})
    o = odds_ratios(k[c], k["y"], ref)
    ors.append(o.assign(variable=c, reference=ref))
    for level, g in k.groupby(c):
        lo, hi = wilson(g["y"].sum(), len(g))
        rates.append({"variable": c, "level": level, "records": len(g),
                      "injuries": int(g["y"].sum()), "rate": g["y"].mean(), "ci_low": lo, "ci_high": hi})
k["company"] = np.where(k["reporting_entity"] == "waymo llc", "Waymo", "Other company")
for c in ["company", "inc_year"]:  # possible confounders
    tests.append({"variable": c, **chi_square_report(k[c], k["y"], SEED)})
pd.DataFrame(tests).round(5).to_csv(TABLES / "04_chi_square.csv", index=False)
pd.concat(ors).round(3).to_csv(TABLES / "04_odds_ratios.csv", index=False)
rates = pd.DataFrame(rates)
rates.round(4).to_csv(TABLES / "04_injury_rate_by_level.csv", index=False)
print(pd.DataFrame(tests).round(4).to_string(index=False))

# 3. Relations between predictors
corr = k[NUM + ["y"]].rename(columns={"y": "injury"}).corr(method="spearman")
corr.round(3).to_csv(TABLES / "04_spearman.csv")
cv = cramers_v_matrix(k[list(CAT) + ["company"]].dropna())
cv.round(3).to_csv(TABLES / "04_cramers_v_predictors.csv")
print("\nSpearman with injury:\n", corr["injury"].round(3).to_string())
print("\nCramer's V between categorical variables:\n", cv.round(2).to_string())

# 4. Figures
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    """Save a figure as PDF (report) and PNG (notebook)."""
    fig.savefig(FIG / name)
    fig.savefig(FIG / name.replace(".pdf", ".png"), dpi=200)

labels = {"speed_mph": "Speed (mph)", "model_year": "Model year", "hour": "Hour",
          "inc_month": "Month", "n_sv_contact": "ADS contact areas",
          "n_cp_contact": "Partner contact areas"}

fig, axes = plt.subplots(2, 3, figsize=(7, 3.8))
for ax, c in zip(axes.flat, NUM):
    v = k[c].dropna()
    bins = np.arange(v.min() - 0.5, v.max() + 1.5) if v.nunique() <= 25 else 30
    ax.hist(v, bins=bins, color=BLUE)
    ax.set_xlabel(labels[c])
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
axes.flat[-1].set_visible(False)  # 5 variables in a 2 x 3 grid
axes[0, 0].set_ylabel("Records")
axes[1, 0].set_ylabel("Records")
fig.tight_layout()
save(fig, "04_histograms.pdf")

rng = np.random.default_rng(SEED)
overall = 100 * k["y"].mean()

# Numeric variables in bands: records per band (top) and injury rate per band (bottom)
BANDS = {
    "Speed (mph)": pd.cut(k["speed_mph"], [-1, 0, 10, 25, 100], labels=["0", "1-10", "11-25", ">25"]),
    "Hour of day": pd.cut(k["hour"], [-1, 5, 11, 17, 23], labels=["0-5", "6-11", "12-17", "18-23"]),
    "Model year": pd.cut(k["model_year"], [0, 2023, 2024, 3000], labels=["<=2023", "2024", "2025+"]),
    "ADS contact areas": pd.cut(k["n_sv_contact"], [-1, 1, 10], labels=["0-1", "2+"]),
    "Partner contact areas": pd.cut(k["n_cp_contact"], [-1, 0, 1, 10], labels=["0", "1", "2+"]),
}
band_rows = []
fig, axes = plt.subplots(2, 5, figsize=(7.2, 3.4), sharey="row")
for j, (name, band) in enumerate(BANDS.items()):
    g = k.groupby(band, observed=True)["y"].agg(n="size", inj="sum")
    ci = np.array([wilson(a, b) for a, b in zip(g["inj"], g["n"])]) * 100
    rate = 100 * g["inj"] / g["n"]
    x = np.arange(len(g))
    axes[0, j].bar(x, g["n"], color="#9AB3CF")
    for xi, n_ in zip(x, g["n"]):
        axes[0, j].text(xi, n_ + 25, f"{n_}", ha="center", fontsize=7)
    axes[1, j].errorbar(x, rate, yerr=np.clip([rate - ci[:, 0], ci[:, 1] - rate], 0, None),
                        fmt="o", color=BLUE, ms=4, capsize=2)
    axes[1, j].axhline(overall, color="grey", ls=":", lw=1)
    for xi, r_ in zip(x, rate):
        axes[1, j].text(xi + 0.12, r_ + 1.2, f"{r_:.0f}%", fontsize=7)
    for ax in axes[:, j]:
        ax.set_xticks(x, list(g.index) if ax is axes[1, j] else [""] * len(x), fontsize=6)
        ax.set_xlim(-0.6, len(g) - 0.4)
    axes[0, j].set_title(name, fontsize=8.5)
    band_rows += [{"variable": name, "band": b_, "records": int(n_), "injuries": int(a_),
                   "rate": r_ / 100, "ci_low": lo / 100, "ci_high": hi / 100}
                  for b_, n_, a_, r_, (lo, hi) in zip(g.index, g["n"], g["inj"], rate, ci)]
axes[0, 0].set_ylabel("Records")
axes[1, 0].set_ylabel("Injury rate (%)")
axes[1, 0].set_ylim(0, 45)
fig.tight_layout()
save(fig, "04_numeric_bands.pdf")
pd.DataFrame(band_rows).round(4).to_csv(TABLES / "04_rates_by_band.csv", index=False)

# Box plots with jitter, for variables where they are readable
fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.8))
for ax, (c, data, title) in zip(axes, [("speed_mph", k[k["speed_mph"] > 0], "Speed, records with speed above 0"),
                                       ("hour", k, "Hour of the day")]):
    groups = [data.loc[data["y"] == 0, c], data.loc[data["y"] == 1, c]]
    ax.boxplot(groups, widths=0.45, showfliers=False)
    for i, v in enumerate(groups, 1):
        ax.scatter(i + rng.uniform(-0.18, 0.18, len(v)), v, s=4, alpha=0.3, color=[BLUE, ORANGE][i - 1])
    ax.set_xticks([1, 2], [f"No injury\n(n = {len(groups[0])})", f"Injury\n(n = {len(groups[1])})"])
    ax.set_title(title, fontsize=8)
fig.tight_layout()
save(fig, "04_boxplots_jitter.pdf")

fig, ax = plt.subplots(figsize=(3.4, 3))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
names = [labels.get(c, "Injury") for c in corr.columns]
ax.set_xticks(range(len(names)), names, rotation=60, ha="right", fontsize=6)
ax.set_yticks(range(len(names)), names, fontsize=6)
for i in range(len(names)):
    for j in range(len(names)):
        ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=5.5,
                color="white" if abs(corr.iloc[i, j]) > 0.6 else "black")
fig.colorbar(im, shrink=0.8)
fig.tight_layout()
save(fig, "04_correlation.pdf")

fig, axes = plt.subplots(1, 2, figsize=(7, 2.8), sharey=True)
for ax, (xc, yc) in zip(axes, [("speed_mph", "n_cp_contact"), ("speed_mph", "n_sv_contact")]):
    jit = rng.uniform(-0.18, 0.18, len(k))
    ax.scatter(k[xc] + rng.uniform(-0.4, 0.4, len(k)), k[yc] + jit, s=4, alpha=0.3,
               c=np.where(k.y == 1, ORANGE, BLUE))
    ax.set_xlabel(labels[xc])
    ax.set_ylabel(labels[yc])
fig.tight_layout()
save(fig, "04_scatter.pdf")

# Injury rate by crash circumstance: one scale, counts on the bars
GROUPS = [("Crash partner", "crash_with"), ("Road type", "roadway_type"),
          ("What the ADS vehicle was doing", "sv_movement")]
sel = [rates[(rates["variable"] == v) & (rates["records"] >= 30)].sort_values("rate", ascending=False)
       for _, v in GROUPS]
fig, axes = plt.subplots(3, 1, figsize=(3.4, 4.8), sharex=True,
                         gridspec_kw={"height_ratios": [len(s) + 0.6 for s in sel]})
for ax, (title, _), r in zip(axes, GROUPS, sel):
    y = np.arange(len(r))[::-1]
    err = 100 * np.clip([r["rate"] - r["ci_low"], r["ci_high"] - r["rate"]], 0, None)
    ax.barh(y, 100 * r["rate"], color=BLUE, height=0.6)
    ax.errorbar(100 * r["rate"], y, xerr=err, fmt="none", ecolor="black", lw=0.8, capsize=2)
    for yy, row in zip(y, r.itertuples()):
        ax.text(100 * row.ci_high + 2.5, yy, f"{row.rate:.0%} ({row.injuries} of {row.records})",
                va="center", fontsize=6)
    ax.set_yticks(y, list(r["level"]), fontsize=6.5)
    ax.axvline(overall, color="grey", ls=":", lw=1)
    ax.set_title(title, fontsize=8, loc="left")
    ax.set_xlim(0, 90)
axes[-1].set_xlabel(f"Injury rate (%) with 95% interval\ndotted line: all records ({overall:.1f}%)")
fig.tight_layout()
save(fig, "04_rates_by_circumstance.pdf")

# Mosaic: column width = number of records, orange part = share with an injury
fig, ax = plt.subplots(figsize=(3.4, 3.6))
x0 = 0.0
for level in k["crash_with"].value_counts().index:
    g = k[k["crash_with"] == level]
    w, share = len(g) / len(k), g["y"].mean()
    ax.add_patch(Rectangle((x0, 0), w, 1 - share, color=BLUE, ec="white", lw=0.8))
    ax.add_patch(Rectangle((x0, 1 - share), w, share, color=ORANGE, ec="white", lw=0.8))
    ax.text(x0 + w / 2, 1.02, f"{level}: {share:.0%} injury",
            rotation=90, ha="center", va="bottom", fontsize=5.5)
    x0 += w
ax.set(xlim=(0, 1), ylim=(0, 1), xticks=[], ylabel="Share of the column's records")
ax.spines[["left", "bottom"]].set_visible(False)
ax.legend(handles=[Rectangle((0, 0), 1, 1, color=ORANGE), Rectangle((0, 0), 1, 1, color=BLUE)],
          labels=["Injury", "No injury"], loc="lower left", fontsize=6, frameon=True)
ax.set_xlabel("Column width = number of records")
fig.subplots_adjust(bottom=0.1, left=0.16, right=0.98, top=0.6)
save(fig, "04_mosaic_partner.pdf")
print("\nfigures:", sorted(p.name for p in FIG.glob("04_*.pdf")))
