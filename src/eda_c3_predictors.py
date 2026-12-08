"""Step 3, C3: predictors against each other, and injury within strata (confounding, Simpson's paradox)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from area_groups import area_groups
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT_FIG = ROOT / "reports" / "figures" / "c3_predictors"
BLUE, ORANGE, GREY = "#4C78A8", "#F58518", "#888888"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
d["y"] = d["injury"].map({"yes": 1, "no": 0})

NAMES = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "Movement",
         "reporting_entity": "Company", "weather": "Weather", "operator_present": "Operator present",
         "speed_mph": "Speed (mph)", "model_year": "Model year", "hour": "Hour",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas"}
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "figure.titlesize": 12,
                     "axes.spines.top": False, "axes.spines.right": False})
NOTE_SIZE = 8.5


def save(fig, name, sub):
    (OUT_FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG / sub / f"{name}.pdf")
    fig.savefig(OUT_FIG / sub / f"{name}.png", dpi=200)
    plt.close(fig)


def cramers_v(a, b):
    t = pd.crosstab(a, b)
    return np.sqrt(stats.chi2_contingency(t, correction=False)[0] / (t.to_numpy().sum() * (min(t.shape) - 1)))


def eta(cat, num):
    """Correlation ratio: how much of a number's variation the category explains (square root)."""
    m = num.mean()
    between = sum(len(s) * (s.mean() - m) ** 2 for _, s in num.groupby(cat))
    return np.sqrt(between / ((num - m) ** 2).sum())


def heatmap(ax, M, title, signed=False):
    """Matrix with values written in the cells."""
    im = ax.imshow(M.to_numpy(dtype=float), cmap="RdBu_r" if signed else "Blues", vmin=-1 if signed else 0, vmax=1)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.iloc[i, j]
            if not (M.shape[0] == M.shape[1] and i == j):
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=NOTE_SIZE,
                        color="white" if abs(v) > 0.6 else "black")
    ax.set_xticks(range(M.shape[1]), [NAMES[c] for c in M.columns], rotation=40, ha="right")
    ax.set_yticks(range(M.shape[0]), [NAMES[c] for c in M.index])
    ax.spines[:].set_visible(False)
    ax.set_title(title)
    return im


# 1. Number - number: Pearson and Spearman
pair = lambda a, b: d[[a, b]].dropna().astype(float)
P = pd.DataFrame(np.eye(len(NUMS)), index=NUMS, columns=NUMS)
S = P.copy()
for i, a in enumerate(NUMS):
    for b in NUMS[i + 1:]:
        p = pair(a, b)
        P.loc[a, b] = P.loc[b, a] = stats.pearsonr(p[a], p[b]).statistic
        S.loc[a, b] = S.loc[b, a] = stats.spearmanr(p[a], p[b]).statistic
P.round(3).to_csv(TABLES / "c3_pearson.csv")
S.round(3).to_csv(TABLES / "c3_spearman.csv")
print("Spearman (numbers):\n" + S.round(2).to_string())

fig, axes = plt.subplots(1, 2, figsize=(14, 6.5))
heatmap(axes[0], P, "Pearson r", signed=True)
im = heatmap(axes[1], S, "Spearman rho (for skewed data)", signed=True)
fig.subplots_adjust(left=0.12, right=0.86, bottom=0.25, top=0.88, wspace=0.5)
fig.colorbar(im, cax=fig.add_axes((0.89, 0.3, 0.015, 0.5)), label="Correlation (-1 to 1)")
fig.suptitle("Numerical predictors: correlation matrices")
save(fig, "num_correlation", "overview")

# Scatter matrix with jitter (whole numbers would fall on each other)
rng = np.random.default_rng(SEED)
JIT = {"speed_mph": 0.4, "model_year": 0.25, "hour": 0.3, "n_sv_contact": 0.15, "n_cp_contact": 0.15}
n = len(NUMS)
fig, axes = plt.subplots(n, n, figsize=(15, 14))
for i, a in enumerate(NUMS):
    for j, b in enumerate(NUMS):
        ax = axes[i, j]
        if i == j:  # diagonal: distribution (one bar per value)
            v = d[a].dropna()
            counts = v.value_counts().sort_index()
            ax.bar(counts.index, counts.to_numpy(), width=0.8 if v.nunique() < 30 else 1.0, color=BLUE)
            ax.set_yticks([])
        elif i > j:  # lower triangle: jittered scatter, y = row variable
            p = pair(a, b)
            ax.scatter(p[b] + rng.uniform(-JIT[b], JIT[b], len(p)), p[a] + rng.uniform(-JIT[a], JIT[a], len(p)),
                       s=3, alpha=0.25, color=BLUE)
        else:  # upper triangle: the two correlations
            ax.text(0.5, 0.5, f"Spearman {S.loc[a, b]:.2f}\nPearson {P.loc[a, b]:.2f}", ha="center", va="center",
                    fontsize=10, transform=ax.transAxes)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.spines[:].set_visible(False)
        if i == n - 1:
            ax.set_xlabel(NAMES[b])
        if j == 0 and i > 0:
            ax.set_ylabel(NAMES[a])
fig.suptitle("Numerical predictors: scatter plots with jitter (lower), distributions (diagonal), correlations (upper)")
fig.tight_layout()
save(fig, "num_scatter_matrix", "overview")

# 2. Category - category: Cramer's V
V = pd.DataFrame(np.eye(len(CATS)), index=CATS, columns=CATS)
for i, a in enumerate(CATS):
    for b in CATS[i + 1:]:
        p = d[[a, b]].dropna()
        V.loc[a, b] = V.loc[b, a] = cramers_v(p[a], p[b])
V.round(3).to_csv(TABLES / "c3_cramers_v.csv")
print("\nCramer's V (categories):\n" + V.round(2).to_string())

# 3. Number - category: correlation ratio eta
E = pd.DataFrame(index=CATS, columns=NUMS, dtype=float)
for a in CATS:
    for b in NUMS:
        p = d[[a, b]].dropna()
        E.loc[a, b] = eta(p[a], p[b].astype(float))
E.round(3).to_csv(TABLES / "c3_eta.csv")
print("\nEta (category explains number):\n" + E.round(2).to_string())

fig, axes = plt.subplots(1, 2, figsize=(16, 7.5), gridspec_kw={"width_ratios": [1, 0.95]})
heatmap(axes[0], V, "Category - category: Cramér's V")
im = heatmap(axes[1], E, "Category (rows) - number (columns): eta")
fig.subplots_adjust(left=0.1, right=0.86, bottom=0.25, top=0.88, wspace=0.45)  # room for slanted labels
fig.colorbar(im, cax=fig.add_axes((0.89, 0.3, 0.015, 0.5)), label="Strength of association (0 = none, 1 = perfect)")
fig.suptitle("Categorical predictors: association with each other and with the numbers")
save(fig, "cat_association", "overview")


# Detail figures for the strong pairs
def top(series, k, other="other"):
    """Keep the k most common levels, the rest as 'other' (only for readable cross tables)."""
    keep = series.value_counts().index[:k]
    return series.where(series.isin(keep) | series.isna(), other)


def share_bars(ax, row, col, title, col_order=None):
    """100% bar per row level: share of each column level; record count on the right."""
    p = d[[row, col]].dropna()
    t = pd.crosstab(p[row], p[col])
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
    if col_order is not None:
        t = t[[c for c in col_order if c in t.columns]]
    shares = t.div(t.sum(axis=1), axis=0) * 100
    pos = np.arange(len(t))[::-1]
    left = np.zeros(len(t))
    if t.shape[1] == 2:
        colors = [BLUE, ORANGE]
    else:  # ordered levels (counts, years): light to dark shades of one colour
        colors = plt.get_cmap("Blues")(np.linspace(0.3, 0.95, t.shape[1]))
    for k, c in enumerate(t.columns):
        ax.barh(pos, shares[c], left=left, color=colors[k], height=0.65, label=f"{c:g}" if isinstance(c, float) else c)
        left += shares[c].to_numpy()
    for p_, n_ in zip(pos, t.sum(axis=1)):
        ax.text(101.5, p_, f"n = {n_}", va="center", fontsize=NOTE_SIZE)
    ax.set_yticks(pos, [f"{lv:g}" if isinstance(lv, float) else lv for lv in t.index])
    ax.set_xlim(0, 115)
    ax.set_xticks(range(0, 101, 20))
    ax.spines["bottom"].set_bounds(0, 100)
    ax.set_xlabel("Share of the row's records (%)")
    ax.legend(title=NAMES.get(col, col), frameon=False, loc="upper left", bbox_to_anchor=(1.08, 1), fontsize=NOTE_SIZE)
    ax.set_title(title)


def area_bars(ax, title):
    """100% bar per crash partner: which sides of the partner were hit (a record can have several)."""
    colors = {"Front": BLUE, "Side": "#54A24B", "Rear": ORANGE, "Top/Bottom": "#B279A2", "none ticked": "#D0D0D0"}
    p = d.dropna(subset=["crash_with", "n_cp_contact"])  # same records as the counts: unknown areas left out
    t = area_groups(p, "n_cp_contact").groupby(p["crash_with"]).sum()
    records = p["crash_with"].value_counts()
    t = t.loc[records.index]
    shares = t.div(t.sum(axis=1), axis=0) * 100
    pos = np.arange(len(t))[::-1]
    left = np.zeros(len(t))
    for a, color in colors.items():
        ax.barh(pos, shares[a], left=left, color=color, height=0.65, label=a, edgecolor="white", linewidth=0.5)
        left += shares[a].to_numpy()
    for p_, n_ in zip(pos, records):
        ax.text(101.5, p_, f"n = {n_}", va="center", fontsize=NOTE_SIZE)
    ax.set_yticks(pos, t.index)
    ax.set_xlim(0, 115)
    ax.set_xticks(range(0, 101, 20))
    ax.spines["bottom"].set_bounds(0, 100)
    ax.set_xlabel("Share of the row's hit sides (%)")
    ax.legend(title="Partner area hit", frameon=False, loc="upper left", bbox_to_anchor=(1.08, 1.05), fontsize=NOTE_SIZE)
    ax.set_title(title)


def box_by(ax, cat, num, title, k=8):
    """Box plot of a number by category level, with jitter; largest k levels."""
    p = d[[cat, num]].dropna()
    order = p[cat].value_counts().index[:k]
    groups = [p.loc[p[cat] == lv, num].astype(float) for lv in order]
    ax.boxplot(groups, orientation="horizontal", widths=0.55, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "white"}, medianprops={"color": "black", "linewidth": 1.8})
    for i, v in enumerate(groups, 1):
        ax.scatter(v + rng.uniform(-0.4, 0.4, len(v)), i + rng.uniform(-0.2, 0.2, len(v)), s=3, alpha=0.25,
                   color=BLUE, zorder=0)
    ax.set_yticks(range(1, len(order) + 1), [f"{lv} (n = {len(g)})" for lv, g in zip(order, groups)])
    ax.invert_yaxis()
    ax.set_xlabel(NAMES[num])
    ax.set_title(title)


d["company3"] = d["reporting_entity"].map(lambda v: v if v in ("waymo llc", "zoox, inc.") or pd.isna(v) else "other")
NAMES["company3"] = "Company (Waymo, Zoox, other)"

fig, axes = plt.subplots(2, 1, figsize=(11, 10), gridspec_kw={"height_ratios": [1.6, 1]})
d["company_top"] = top(d["reporting_entity"], 8, "other companies")
NAMES["company_top"] = "Company"
share_bars(axes[0], "company_top", "operator_present",
           f"Operator present by company (V = {V.loc['reporting_entity', 'operator_present']:.2f})",
           col_order=["no", "yes"])
area_bars(axes[1], "Partner contact areas by crash partner")
fig.tight_layout()
save(fig, "pairs_company_operator_partner_contact", "variables")

fig, axes = plt.subplots(1, 2, figsize=(16, 6))
box_by(axes[0], "sv_movement", "speed_mph", f"Speed by movement (eta = {E.loc['sv_movement', 'speed_mph']:.2f})")
box_by(axes[1], "roadway_type", "speed_mph", f"Speed by road type (eta = {E.loc['roadway_type', 'speed_mph']:.2f})")
fig.tight_layout()
save(fig, "pairs_speed_movement_road", "variables")

fig, ax = plt.subplots(figsize=(11, 4.5))
d["model_year_band"] = pd.cut(d["model_year"], [0, 2021, 2023, 2024, 2025, 3000],
                              labels=["<=2021", "2022-23", "2024", "2025", "2026+"])
NAMES["model_year_band"] = "Model year"
share_bars(ax, "company_top", "model_year_band",
           f"Model year by company (eta = {E.loc['reporting_entity', 'model_year']:.2f})",
           col_order=["<=2021", "2022-23", "2024", "2025", "2026+"])
fig.tight_layout()
save(fig, "pairs_company_model_year", "variables")

# 4. Three-way: odds ratio of injury within strata (crude vs Mantel-Haenszel; Breslow-Day for equal odds)
CONTRASTS = {  # name: (exposed, reference), both as masks on d
    "Vulnerable road user vs light vehicle": (d["crash_with"] == "vulnerable road user", d["crash_with"] == "light vehicle"),
    "Parking lot vs street": (d["roadway_type"] == "parking lot", d["roadway_type"] == "street"),
    "Operator present vs not": (d["operator_present"] == "yes", d["operator_present"] == "no"),
    "Model year <= 2023 vs 2024+": (d["model_year"] <= 2023, d["model_year"] >= 2024),
    "ADS contact areas 2+ vs 1": (d["n_sv_contact"] >= 2, d["n_sv_contact"] == 1),
    "Partner contact areas 2+ vs 1": (d["n_cp_contact"] >= 2, d["n_cp_contact"] == 1),
}
STRATA = {
    "company": d["reporting_entity"].map(lambda v: "Waymo" if v == "waymo llc" else ("other" if pd.notna(v) else v)),
    "year": d["inc_year"].astype("Int64").astype(str).replace("<NA>", np.nan),
    "partner": d["crash_with"].map(lambda v: "light vehicle" if v == "light vehicle" else ("other" if pd.notna(v) else v)),
}


def or_ci(t):
    """Odds ratio and Woolf 95% interval of a 2x2 table [[exp yes, exp no], [ref yes, ref no]]; +0.5 if a cell is 0."""
    t = t.astype(float) + 0.5 * (t == 0).any()
    o = t[0, 0] * t[1, 1] / (t[0, 1] * t[1, 0])
    se = np.sqrt((1 / t).sum())
    return o, np.exp(np.log(o) - 1.96 * se), np.exp(np.log(o) + 1.96 * se)


def table(mask):
    s = d[mask & d["y"].notna()]
    return s


strata_rows = []
for name, (exp, ref) in CONTRASTS.items():
    g = d[(exp | ref) & d["y"].notna()].assign(e=exp.astype(int))
    crude = np.array([[((g.e == 1) & (g.y == 1)).sum(), ((g.e == 1) & (g.y == 0)).sum()],
                      [((g.e == 0) & (g.y == 1)).sum(), ((g.e == 0) & (g.y == 0)).sum()]])
    o, lo, hi = or_ci(crude)
    strata_rows.append({"contrast": name, "stratified_by": "-", "row": "crude", "odds_ratio": o, "ci_low": lo,
                        "ci_high": hi, "n": int(crude.sum()), "exposed_injured": int(crude[0, 0])})
    for sname, svar in STRATA.items():
        if name.startswith("Vulnerable") and sname == "partner":
            continue  # the contrast is the partner itself
        tables, levels = [], []
        for lv in sorted(svar.dropna().unique()):
            s = g[svar.loc[g.index] == lv]
            t = np.array([[((s.e == 1) & (s.y == 1)).sum(), ((s.e == 1) & (s.y == 0)).sum()],
                          [((s.e == 0) & (s.y == 1)).sum(), ((s.e == 0) & (s.y == 0)).sum()]])
            if t.sum(axis=1).min() == 0:  # a stratum without exposed or reference records says nothing
                continue
            o, lo, hi = or_ci(t)
            strata_rows.append({"contrast": name, "stratified_by": sname, "row": f"{sname}: {lv}", "odds_ratio": o,
                                "ci_low": lo, "ci_high": hi, "n": int(t.sum()), "exposed_injured": int(t[0, 0])})
            tables.append(t.astype(float) + 0.5 * (t == 0).any())
            levels.append(lv)
        if len(tables) >= 2:
            st = StratifiedTable(tables)
            lo, hi = st.oddsratio_pooled_confint()
            strata_rows.append({"contrast": name, "stratified_by": sname, "row": f"Mantel-Haenszel ({sname})",
                                "odds_ratio": st.oddsratio_pooled, "ci_low": lo, "ci_high": hi,
                                "n": int(sum(t.sum() for t in tables)), "breslow_day_p": st.test_equal_odds().pvalue})
strata = pd.DataFrame(strata_rows)
strata.round(4).to_csv(TABLES / "c3_strata.csv", index=False)
print("\nOdds ratios of injury: crude, within strata and Mantel-Haenszel")
print(strata.round(3)[["contrast", "row", "n", "odds_ratio", "ci_low", "ci_high", "breslow_day_p"]].to_string(index=False))

# Simpson check: does the direction change after stratifying?
crude_dir = strata[strata.row == "crude"].set_index("contrast")["odds_ratio"].gt(1)
mh = strata[strata.row.str.startswith("Mantel")]
flips = mh[mh["odds_ratio"].gt(1).to_numpy() != crude_dir.loc[mh["contrast"]].to_numpy()]
print("\ndirection changes (crude vs Mantel-Haenszel):", "none" if flips.empty else flips[["contrast", "row"]].to_string())

fig, axes = plt.subplots(3, 2, figsize=(16, 15))
for ax, name in zip(axes.flat, CONTRASTS):
    s = strata[strata.contrast == name].reset_index(drop=True)
    pos = np.arange(len(s))[::-1]
    for p_, r in zip(pos, s.itertuples()):
        kind = "crude" if r.row == "crude" else ("mh" if r.row.startswith("Mantel") else "stratum")
        color = {"crude": "black", "mh": ORANGE, "stratum": BLUE}[kind]
        ax.hlines(p_, r.ci_low, r.ci_high, color=color, lw=2.5 if kind != "stratum" else 1.8)
        ax.scatter(r.odds_ratio, p_, color=color, s=55 if kind != "stratum" else 35, zorder=3,
                   marker="D" if kind == "mh" else "o", edgecolor="white")
        note = f"{r.odds_ratio:.2f} ({r.ci_low:.2f}-{r.ci_high:.2f})"
        if kind == "mh":
            note += f", BD p = {r.breslow_day_p:.2f}"
        ax.text(1.02, p_, note, transform=ax.get_yaxis_transform(), va="center", fontsize=NOTE_SIZE)
    ax.axvline(1, color="black", lw=1)
    crude_or = s.loc[0, "odds_ratio"]
    ax.axvline(crude_or, color=GREY, ls="--", lw=1)
    ax.set_xscale("log")
    ticks = [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30]
    lo_, hi_ = max(s["ci_low"].min() * 0.8, 0.005), min(s["ci_high"].max() * 1.25, 100)
    ax.set_xticks([t for t in ticks if lo_ <= t <= hi_], [f"{t:g}" for t in ticks if lo_ <= t <= hi_])
    ax.minorticks_off()
    ax.set_xlim(lo_, hi_)
    ax.set_yticks(pos, [f"{r.row} (n = {r.n})" for r in s.itertuples()])
    ax.set_xlabel("Odds ratio of injury, 95% interval (log scale)")
    ax.set_title(name)
fig.suptitle("Injury odds ratio before and after stratifying (Simpson's paradox check)\n"
             "black: crude; blue: within each stratum; orange diamond: Mantel-Haenszel; "
             "dashed: crude value; BD: Breslow-Day test of equal odds ratios")
fig.tight_layout(rect=(0, 0, 0.93, 0.97))
save(fig, "strata_odds_ratios", "overview")

# 5. Collinearity: generalized VIF of a draft predictor set (rare levels grouped only here)
X = pd.DataFrame(index=d.index)
grouped = {
    "crash_with": d["crash_with"],
    "roadway_type": d["roadway_type"].where(d["roadway_type"].isin(["street", "intersection", "parking lot"]), "other")
                    .where(d["roadway_type"].notna()),
    "sv_movement": d["sv_movement"].where(d["sv_movement"].isin(["stopped", "proceeding straight", "parked"]), "other")
                   .where(d["sv_movement"].notna()),
    "reporting_entity": d["company3"],
    "weather": d["weather"].replace({"other adverse": "rain"}),
    "operator_present": d["operator_present"],
}
blocks = {}
for c, s in grouped.items():
    dummies = pd.get_dummies(s, prefix=c, drop_first=True, dtype=float).where(s.notna())
    blocks[c] = list(dummies.columns)
    X = X.join(dummies)
for c in NUMS:
    X[c] = d[c].astype(float)
    blocks[c] = [c]
X = X.dropna()
R = np.corrcoef(X.to_numpy(), rowvar=False)
cols = list(X.columns)
det_all = np.linalg.det(R)
gvif_rows = []
for c, idx_cols in blocks.items():
    i = [cols.index(x) for x in idx_cols]
    o = [k for k in range(len(cols)) if k not in i]
    g = np.linalg.det(R[np.ix_(i, i)]) * np.linalg.det(R[np.ix_(o, o)]) / det_all
    gvif_rows.append({"variable": c, "df": len(i), "gvif": g, "gvif_adjusted": g ** (1 / (2 * len(i)))})
gvif = pd.DataFrame(gvif_rows).sort_values("gvif_adjusted", ascending=False)
gvif.round(3).to_csv(TABLES / "c3_gvif.csv", index=False)
print(f"\nGeneralized VIF ({len(X)} complete records; GVIF^(1/(2df)) above 2.2 ~ VIF above 5):")
print(gvif.round(2).to_string(index=False))

fig, ax = plt.subplots(figsize=(8, 4.5))
pos = np.arange(len(gvif))[::-1]
ax.barh(pos, gvif["gvif_adjusted"], color=[ORANGE if v > 2.2 else BLUE for v in gvif["gvif_adjusted"]])
for p_, v in zip(pos, gvif["gvif_adjusted"]):
    ax.text(v + 0.02, p_, f"{v:.2f}", va="center", fontsize=NOTE_SIZE)
ax.axvline(np.sqrt(5), color=GREY, ls="--", lw=1)
ax.text(np.sqrt(5), len(gvif) - 0.4, " limit (VIF 5)", fontsize=NOTE_SIZE, color=GREY)
ax.set_yticks(pos, [NAMES[c] for c in gvif["variable"]])
ax.set_xlabel("GVIF^(1/(2 df)) (1 = no overlap with the other predictors)")
ax.set_title(f"Collinearity of a draft predictor set ({len(X)} complete records)")
fig.tight_layout()
save(fig, "collinearity_gvif", "overview")
