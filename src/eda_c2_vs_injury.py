"""Step 3, C2: each predictor against injury, on the data with its gaps (known values of each pair).

Run before Within ODD and month were dropped; both are read back from the raw file (restore_dropped).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from area_groups import PREFIX, area_groups
from eda_tools import chi_square_report, gamma_somers, odds_ratios, wilson, restore_dropped
from matplotlib.patches import Rectangle
from scipy import stats

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT_FIG = ROOT / "reports" / "figures" / "c2_vs_injury"
BLUE, ORANGE, GREY = "#4C78A8", "#F58518", "#888888"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
d = restore_dropped(d)
k = d.dropna(subset=["injury"]).copy()  # 1,716 records with a known outcome
k["y"] = (k["injury"] == "yes").astype(int)
OVERALL = k["y"].mean()

NAMES = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "Movement",
         "reporting_entity": "Company", "weather": "Weather", "operator_present": "Operator present",
         "within_odd": "Within ODD", "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas",
         "speed_mph": "Speed (mph)", "hour": "Hour", "inc_month": "Month", "model_year": "Model year"}
NOMINAL = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "operator_present", "within_odd"]
ORDERED = {"weather": ["clear", "partly cloudy", "cloudy", "rain", "other adverse"],  # least to most severe
           "n_sv_contact": [1, 2, 3, 4], "n_cp_contact": [0, 1, 2, 3]}
BANDS = {  # numeric variables in bands, for rates and the empirical logit
    "speed_mph": ([-1, 0, 5, 10, 20, 30, 100], ["0", "1-5", "6-10", "11-20", "21-30", "31+"]),
    "hour": ([-1, 2, 5, 8, 11, 14, 17, 20, 23], ["0-2", "3-5", "6-8", "9-11", "12-14", "15-17", "18-20", "21-23"]),
    "inc_month": ([0] + list(range(1, 13)), [str(m) for m in range(1, 13)]),
    "model_year": ([0, 2021, 2023, 2024, 2025, 3000], ["<=2021", "2022-23", "2024", "2025", "2026+"]),
}

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "figure.titlesize": 12,
                     "axes.spines.top": False, "axes.spines.right": False})
NOTE_SIZE = 8.5


def save(fig, name, sub):
    (OUT_FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG / sub / f"{name}.pdf")
    fig.savefig(OUT_FIG / sub / f"{name}.png", dpi=200)
    plt.close(fig)


# 1. Tests and rates per level (categorical and counts)
tests, rates, ors = [], [], []
for c in NOMINAL + list(ORDERED):
    g = k.dropna(subset=[c])
    r = chi_square_report(g[c], g["y"], SEED)
    small = r["cells_expected_below_5"] > 0.2  # Cochran's rule fails: use the resampled p-value
    p = r["p_permutation"] if small else r["p_chi2"]
    if r["levels"] == 2:  # 2 x 2: Fisher's exact test
        p = stats.fisher_exact(pd.crosstab(g[c], g["y"]).to_numpy())[1]
    row = {"variable": c, "n": r["n"], "levels": r["levels"], "chi2": r["chi2"], "df": r["df"],
           "p_value": p, "p_from": "Fisher" if r["levels"] == 2 else ("permutation" if small else "chi-square"),
           "cramers_v": r["cramers_v"], "cells_expected_below_5": r["cells_expected_below_5"]}
    if c in ORDERED:
        codes = g[c].map({lv: i for i, lv in enumerate(ORDERED[c])})
        row["gamma"], row["somers_d"] = gamma_somers(codes, g["y"])
    tests.append(row)
    ref = g[c].value_counts().idxmax()
    ors.append(odds_ratios(g[c], g["y"], ref).assign(variable=c, reference=ref))
    for level, s in g.groupby(c):
        lo, hi = wilson(s["y"].sum(), len(s))
        rates.append({"variable": c, "level": level, "records": len(s), "injuries": int(s["y"].sum()),
                      "rate": s["y"].mean(), "ci_low": lo, "ci_high": hi})

# 2. Numeric variables: summaries by injury, point-biserial r, rates and empirical logit per band
num_rows, band_rows = [], []
for c, (edges, labels) in BANDS.items():
    g = k.dropna(subset=[c])
    for lab, s in [("no injury", g[g.y == 0]), ("injury", g[g.y == 1])]:
        q1, med, q3 = s[c].quantile([0.25, 0.5, 0.75])
        num_rows.append({"variable": c, "group": lab, "n": len(s), "mean": s[c].mean(), "sd": s[c].std(),
                         "q1": q1, "median": med, "q3": q3})
    rpb = stats.pointbiserialr(g["y"], g[c])
    tests.append({"variable": c, "n": len(g), "point_biserial_r": rpb.statistic,
                  "spearman_rho": stats.spearmanr(g["y"], g[c]).statistic})
    band = pd.cut(g[c], edges, labels=labels)
    for lab, s in g.groupby(band, observed=True):
        lo, hi = wilson(s["y"].sum(), len(s))
        a = s["y"].sum()
        band_rows.append({"variable": c, "band": lab, "records": len(s), "injuries": int(a), "rate": s["y"].mean(),
                          "ci_low": lo, "ci_high": hi, "mean_value": s[c].mean(),
                          "empirical_logit": np.log((a + 0.5) / (len(s) - a + 0.5))})
    if c in ["model_year"]:  # ordered bands: trend measure
        row = tests[-1]
        row["gamma"], row["somers_d"] = gamma_somers(band.cat.codes, g["y"])

tests = pd.DataFrame(tests)
rates, bands = pd.DataFrame(rates), pd.DataFrame(band_rows)
tests.round(5).to_csv(TABLES / "c2_tests.csv", index=False)
rates.round(4).to_csv(TABLES / "c2_rates.csv", index=False)
or_all = pd.concat(ors)
or_all.round(3).to_csv(TABLES / "c2_odds_ratios.csv", index=False)
pd.DataFrame(num_rows).round(3).to_csv(TABLES / "c2_numeric_by_injury.csv", index=False)
bands.round(4).to_csv(TABLES / "c2_rates_by_band.csv", index=False)
print(f"injury share, known outcome: {OVERALL:.3f} ({k['y'].sum()} of {len(k)})\n")
print(tests.round(4).to_string(index=False))
print("\n" + pd.concat(ors).round(2)[["variable", "reference", "level", "records", "odds_ratio", "ci_low",
                                     "ci_high"]].to_string(index=False))


# 3. Figures
RED_TEXT = "#C0392B"  # labels of levels with fewer than 30 records


def level_table(c):
    """Rates of one variable, in its natural order (ordered) or by size (nominal)."""
    r = rates[rates["variable"] == c].copy()
    if c in ORDERED:
        return r.set_index("level").loc[[lv for lv in ORDERED[c] if lv in set(r["level"])]].reset_index()
    return r.sort_values("records", ascending=False)


def label(lv):
    return f"{lv:g}" if isinstance(lv, float) else str(lv)


def share_panel(ax, c):
    """100% bar per level (a mosaic plot with equal widths): orange = injured, blue = not injured."""
    if c in PREFIX:  # sides hit, not the number of areas; groups overlap, so no single test
        g = area_groups(k, c)
        r = pd.DataFrame([{"level": a, "records": int(g[a].sum()), "injuries": int(k.loc[g.index, "y"][g[a]].sum())}
                          for a in g if g[a].any()])
        r["rate"] = r["injuries"] / r["records"]
    else:
        r = level_table(c)
    pos = np.arange(len(r))[::-1]
    ax.barh(pos, 100 * r["rate"], color=ORANGE, height=0.65)
    ax.barh(pos, 100 * (1 - r["rate"]), left=100 * r["rate"], color=BLUE, height=0.65)
    for p_, row in zip(pos, r.itertuples()):
        ax.text(101.5, p_, f"{row.rate:.0%} injured ({row.injuries} of {row.records})", va="center",
                fontsize=NOTE_SIZE)
    ax.set_yticks(pos, [label(lv) for lv in r["level"]])
    for tick, n in zip(ax.get_yticklabels(), r["records"]):
        if n < 30:
            tick.set_color(RED_TEXT)
    ax.axvline(100 * OVERALL, color="black", ls="--", lw=1)
    ax.set_xlim(0, 145)
    ax.set_xticks(range(0, 101, 20))
    ax.spines["bottom"].set_bounds(0, 100)
    ax.set_xlabel("Share of the level's records (%)")
    if c in PREFIX:
        ax.set_title(f"{NAMES[c]}: injury share by side hit (a record can have several)")
        return
    t = tests.set_index("variable").loc[c]
    extra = f", gamma {t['gamma']:.2f}" if c in ORDERED else ""
    ax.set_title(f"{NAMES[c]}: p = {t['p_value']:.3g} ({t['p_from']}), V = {t['cramers_v']:.2f}{extra}")


def or_panel(ax, c):
    """Forest plot of odds ratios against the most common level (log scale; 1 = same odds)."""
    o = or_all[or_all["variable"] == c].set_index("level")
    ref = or_all.loc[or_all["variable"] == c, "reference"].iloc[0]
    levels = [lv for lv in level_table(c)["level"] if lv == ref or lv in o.index]
    pos = np.arange(len(levels))[::-1]
    for p_, lv in zip(pos, levels):
        if lv == ref:
            ax.scatter(1, p_, s=45, facecolor="white", edgecolor="black", zorder=3)
            text = "reference"
        else:
            row = o.loc[lv]
            color = ORANGE if row["ci_low"] > 1 else (BLUE if row["ci_high"] < 1 else GREY)
            ax.hlines(p_, row["ci_low"], row["ci_high"], color=color, lw=2.5)
            ax.scatter(row["odds_ratio"], p_, s=45, color=color, zorder=3, edgecolor="white")
            text = f"{row['odds_ratio']:.2f} ({row['ci_low']:.2f}-{row['ci_high']:.2f})"
        ax.text(1.02, p_, text, transform=ax.get_yaxis_transform(), va="center", fontsize=NOTE_SIZE)
    ax.axvline(1, color="black", lw=1)
    ax.set_xscale("log")
    ticks = [0.01, 0.03, 0.1, 0.3, 1, 3, 10]  # plain numbers, not powers of ten
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.minorticks_off()
    ax.set_yticks(pos, [label(lv) for lv in levels])
    ax.set_ylim(-0.7, len(levels) - 0.3)
    ax.set_xlabel("Odds ratio of injury, 95% interval (log scale)")
    ax.set_title(f"{NAMES[c]}: odds ratios against '{label(ref)}'")


def box_panel(ax, c):
    """Values by injury: box plot with jittered dots (whole numbers would fall on each other)."""
    g = k.dropna(subset=[c])
    rng = np.random.default_rng(SEED)
    groups = [g.loc[g.y == 0, c], g.loc[g.y == 1, c]]
    ax.boxplot(groups, widths=0.5, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "white", "linewidth": 1}, medianprops={"color": "black", "linewidth": 1.8})
    for i, v in enumerate(groups, 1):
        ax.scatter(i + rng.uniform(-0.2, 0.2, len(v)), v + rng.uniform(-0.3, 0.3, len(v)), s=4, alpha=0.25,
                   color=[BLUE, ORANGE][i - 1], zorder=0)
    ax.set_xticks([1, 2], [f"no injury\n(n = {len(groups[0])})", f"injury\n(n = {len(groups[1])})"])
    ax.set_ylabel(NAMES[c])
    t = tests.set_index("variable").loc[c]
    ax.set_title(f"{NAMES[c]} by injury (point-biserial r = {t['point_biserial_r']:.2f})")


def grouped_panel(ax, c):
    """Few whole-number values: share of each injury group per value (a box plot would collapse)."""
    g = k.dropna(subset=[c])
    values = np.sort(g[c].unique())
    x = np.arange(len(values))
    for shift, yv, color, name in [(-0.2, 0, BLUE, "no injury"), (0.2, 1, ORANGE, "injury")]:
        s = g.loc[g.y == yv, c]
        share = s.value_counts(normalize=True).reindex(values, fill_value=0)
        ax.bar(x + shift, 100 * share, width=0.4, color=color, label=f"{name} (n = {len(s)})")
    ax.set_xticks(x, [f"{v:g}" for v in values])
    ax.set_xlabel(NAMES[c])
    ax.set_ylabel("Share of the group (%)")
    ax.legend(frameon=False)
    t = tests.set_index("variable").loc[c]
    ax.set_title(f"{NAMES[c]} by injury (point-biserial r = {t['point_biserial_r']:.2f})")


def logistic_panel(ax, c):
    """Injury (0/1, jittered) against x, logistic fit with 95% band, and observed rates per band."""
    import statsmodels.api as sm
    g = k.dropna(subset=[c])
    rng = np.random.default_rng(SEED)
    ax.scatter(g[c] + rng.uniform(-0.3, 0.3, len(g)), g["y"] + rng.uniform(-0.04, 0.04, len(g)),
               s=4, alpha=0.2, color=np.where(g["y"] == 1, ORANGE, BLUE))
    fit = sm.Logit(g["y"], sm.add_constant(g[c].astype(float))).fit(disp=0)
    grid = np.linspace(g[c].min(), g[c].max(), 200)
    X = sm.add_constant(grid)
    eta = X @ fit.params.to_numpy()
    se = np.sqrt(np.einsum("ij,jk,ik->i", X, fit.cov_params().to_numpy(), X))
    expit = lambda z: 1 / (1 + np.exp(-z))
    ax.fill_between(grid, expit(eta - 1.96 * se), expit(eta + 1.96 * se), color="black", alpha=0.15, lw=0)
    ax.plot(grid, expit(eta), color="black", lw=1.5, label="logistic fit, 95% band")
    b = bands[bands["variable"] == c]
    ax.scatter(b["mean_value"], b["rate"], marker="s", s=30, facecolor="white", edgecolor="black", zorder=3,
               label="observed rate per band")
    ax.axhline(OVERALL, color=GREY, ls="--", lw=1)
    ax.set_ylim(-0.08, 1.08)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1], ["0\n(no injury)", "0.2", "0.4", "0.6", "0.8", "1\n(injury)"])
    ax.set_xlabel(NAMES[c])
    ax.set_ylabel("Probability of injury")
    ax.legend(frameon=False, loc="center right", fontsize=NOTE_SIZE)
    or_unit, p = np.exp(fit.params.iloc[1]), fit.pvalues.iloc[1]
    ax.set_title(f"{NAMES[c]}: logistic fit (OR per unit {or_unit:.3f}, p = {p:.2g})")


def logit_panel(ax, c):
    b = bands[bands["variable"] == c]
    ax.plot(b["mean_value"], b["empirical_logit"], "o-", color=BLUE)
    ax.set_xlabel(f"{NAMES[c]} (mean of the band)")
    ax.set_ylabel("log-odds of injury")
    ax.set_title(f"{NAMES[c]}: empirical logit (straight line = linear in log-odds)")


SHARE_NOTE = (f"orange: injured, blue: not injured; dashed: all records {OVERALL:.1%}; "
              f"red label: fewer than 30 records")
OR_NOTE = "odds ratios only for levels with 20 or more records; orange: higher odds, blue: lower, grey: unclear"
for c in NOMINAL + list(ORDERED):
    n_levels = (rates["variable"] == c).sum()
    has_or = c not in PREFIX and (or_all["variable"] == c).any()
    fig, axes = plt.subplots(1, 2 if has_or else 1, figsize=(16 if has_or else 9, 1.8 + 0.42 * n_levels),
                             squeeze=False)
    share_panel(axes[0, 0], c)
    if has_or:
        or_panel(axes[0, 1], c)
    fig.suptitle(SHARE_NOTE + ("\n" + OR_NOTE if has_or else ""), fontsize=NOTE_SIZE + 0.5)
    fig.tight_layout()
    save(fig, c, "variables")
for c in BANDS:
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    (grouped_panel if c == "model_year" else box_panel)(axes[0], c)
    logistic_panel(axes[1], c)
    logit_panel(axes[2], c)
    fig.tight_layout()
    save(fig, c, "variables")

GROUPS = {"cat_crash": ("Injury share by crash situation", ["crash_with", "roadway_type", "sv_movement", "weather"]),
          "cat_vehicle": ("Injury share by company, operator and design domain",
                          ["reporting_entity", "operator_present", "within_odd"]),
          "count_contact": ("Injury share by contact area", ["n_sv_contact", "n_cp_contact"])}
for name, (title, cols) in GROUPS.items():
    heights = [(rates["variable"] == c).sum() + 2 for c in cols]
    fig, axes = plt.subplots(len(cols), 1, figsize=(10, 0.42 * sum(heights) + 0.9 * len(cols)),
                             gridspec_kw={"height_ratios": heights})
    for ax, c in zip(axes, cols):
        share_panel(ax, c)
    fig.suptitle(f"{title}\n({SHARE_NOTE})")
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    save(fig, name, "overview")

# All odds ratios in one forest plot, one block per variable
or_vars = [c for c in NOMINAL + list(ORDERED) if (or_all["variable"] == c).any()]
heights = [(or_all["variable"] == c).sum() + 1 for c in or_vars]
fig, axes = plt.subplots(len(or_vars), 1, figsize=(10, 0.38 * sum(heights) + 0.75 * len(or_vars)),
                         gridspec_kw={"height_ratios": heights}, sharex=True)
for ax, c in zip(axes, or_vars):
    or_panel(ax, c)
    if ax is not axes[-1]:
        ax.set_xlabel("")
fig.suptitle(f"Odds ratios of injury against the most common level\n({OR_NOTE})")
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "odds_ratios", "overview")

fig, axes = plt.subplots(2, 4, figsize=(22, 10))  # numeric: groups compared, then the logistic fit
for j, c in enumerate(BANDS):
    (grouped_panel if c == "model_year" else box_panel)(axes[0, j], c)
    logistic_panel(axes[1, j], c)
fig.suptitle("Numerical variables against injury (top: the two groups; bottom: injury 0/1 with jitter, "
             "logistic fit and observed rates)")
fig.tight_layout()
save(fig, "num", "overview")


# Association matrix: every pair of variables on a 0-1 scale
def eta(cat, num):
    """Correlation ratio: share of the variation of a number explained by a category (square root)."""
    m = num.mean()
    between = sum(len(s) * (s.mean() - m) ** 2 for _, s in num.groupby(cat))
    return np.sqrt(between / ((num - m) ** 2).sum())


def cramers_v(a, b):
    t = pd.crosstab(a, b)
    return np.sqrt(stats.chi2_contingency(t, correction=False)[0] / (t.to_numpy().sum() * (min(t.shape) - 1)))


CATS = ["injury"] + NOMINAL + ["weather"]
NUMS = ["n_sv_contact", "n_cp_contact", "speed_mph", "hour", "inc_month", "model_year"]
cols = CATS + NUMS
M = pd.DataFrame(np.eye(len(cols)), index=cols, columns=cols)
for i, a in enumerate(cols):
    for b in cols[i + 1:]:
        p = d[[a, b]].dropna()
        if a in CATS and b in CATS:
            v = cramers_v(p[a], p[b])
        elif a in NUMS and b in NUMS:
            v = abs(stats.spearmanr(p[a], p[b]).statistic)
        else:
            cat, num = (a, b) if a in CATS else (b, a)
            v = eta(p[cat], p[num].astype(float))
        M.loc[a, b] = M.loc[b, a] = v
M.round(3).to_csv(TABLES / "c2_association_matrix.csv")
names = {**NAMES, "injury": "Injury"}
fig, ax = plt.subplots(figsize=(11, 9.5))
im = ax.imshow(M.to_numpy(), cmap="Blues", vmin=0, vmax=1)
for i in range(len(cols)):
    for j in range(len(cols)):
        if i != j:
            val = M.iloc[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=NOTE_SIZE,
                    color="white" if val > 0.6 else "black")
ax.set_xticks(range(len(cols)), [names[c] for c in cols], rotation=45, ha="right")
ax.set_yticks(range(len(cols)), [names[c] for c in cols])
for t in ax.get_xticklabels()[:1] + ax.get_yticklabels()[:1]:
    t.set_fontweight("bold")  # the outcome
ax.axhline(0.5, color="black", lw=1.2)
ax.axvline(0.5, color="black", lw=1.2)
ax.spines[:].set_visible(False)
fig.colorbar(im, ax=ax, shrink=0.7, label="Strength of association (0 = none, 1 = perfect)")
ax.set_title("Association between all variables (first row: with injury)\n"
             "category-category: Cramér's V; category-number: correlation ratio (eta); "
             "number-number: |Spearman rho|", fontsize=11)
fig.tight_layout()
save(fig, "association_matrix", "overview")

# Mosaic: crash partner (width = records, orange = share with an injury)
fig, ax = plt.subplots(figsize=(9, 6))
x0, g = 0.0, k.dropna(subset=["crash_with"])
for level in g["crash_with"].value_counts().index:
    s = g[g["crash_with"] == level]
    w, share = len(s) / len(g), s["y"].mean()
    ax.add_patch(Rectangle((x0, 0), w, 1 - share, color=BLUE, ec="white", lw=1.5))
    ax.add_patch(Rectangle((x0, 1 - share), w, share, color=ORANGE, ec="white", lw=1.5))
    ax.text(x0 + w / 2, -0.02, f"{level} (n = {len(s)})", ha="right", va="top", rotation=50,
            rotation_mode="anchor", fontsize=9)  # slanted: narrow columns would overlap
    inside = share > 0.08
    ax.text(x0 + w / 2, 1 - share / 2 if inside else 1.03, f"{share:.0%}", ha="center", va="center",
            fontsize=NOTE_SIZE, color="white" if inside else "black", rotation=90 if w < 0.05 else 0)
    x0 += w
ax.set(xlim=(0, 1), ylim=(0, 1.08), xticks=[])
ax.set_ylabel("Share of the column's records")
ax.legend(handles=[Rectangle((0, 0), 1, 1, color=ORANGE), Rectangle((0, 0), 1, 1, color=BLUE)],
          labels=["injury", "no injury"], loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
ax.set_title("Mosaic plot: crash partner and injury (column width = number of records)")
fig.tight_layout()
save(fig, "mosaic_crash_partner", "overview")
