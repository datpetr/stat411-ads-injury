"""Step 3, C4: missingness before imputation (real gaps and the created MCAR gaps)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from eda_tools import wilson
from matplotlib.patches import Patch
from scipy import stats

SEED = 411
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT_FIG = ROOT / "reports" / "figures" / "c4_missingness"
BLUE, ORANGE, GREY, DARK = "#4C78A8", "#F58518", "#888888", "#1F3B57"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
mask = pd.read_csv(ROOT / "data/processed/missing_mask_current.csv", keep_default_na=False, na_values=[""])

NAMES = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "Movement",
         "reporting_entity": "Company", "weather": "Weather", "operator_present": "Operator present",
         "speed_mph": "Speed (mph)", "model_year": "Model year", "hour": "Hour",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas", "injury": "Injury",
         "inc_year": "Year of crash"}
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
PRED = CATS + NUMS

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "figure.titlesize": 12,
                     "axes.spines.top": False, "axes.spines.right": False})
NOTE_SIZE = 8.5


def save(fig, name, sub):
    (OUT_FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG / sub / f"{name}.pdf")
    fig.savefig(OUT_FIG / sub / f"{name}.png", dpi=200)
    plt.close(fig)


# Which gaps are real and which were created
miss = d[PRED].isna()
created = pd.DataFrame(False, index=d.index, columns=PRED)
pos = pd.Series(d.index, index=d["report_id"])
for c, sub in mask.groupby("column"):
    created.loc[pos.loc[sub["report_id"]].to_numpy(), c] = True
real = miss & ~created

# 1. How much: per variable and per record
per_var = pd.DataFrame({"real": real.sum(), "created": created.sum(), "missing": miss.sum()})
per_var["percent"] = 100 * per_var["missing"] / len(d)
per_var.loc["injury"] = [d["injury"].isna().sum(), 0, d["injury"].isna().sum(), 100 * d["injury"].isna().mean()]
per_var.round(2).to_csv(TABLES / "c4_missing_per_variable.csv", index_label="variable")
per_rec = miss.sum(axis=1)
print(per_var.round(1).to_string())
print("\ngaps per record:\n" + per_rec.value_counts().sort_index().to_string())
print(f"complete records: {(per_rec == 0).sum()} of {len(d)}; with known injury too: "
      f"{((per_rec == 0) & d['injury'].notna()).sum()}")

fig, axes = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1.3, 1]})
ax = axes[0]
pv = per_var.sort_values("missing")
yp = np.arange(len(pv))
ax.barh(yp, pv["real"], color=DARK, label="real (in the NHTSA data)")
ax.barh(yp, pv["created"], left=pv["real"], color="#9AB3CF", label="created at random (7% target)")
for i, r in zip(yp, pv.itertuples()):
    ax.text(r.missing + 3, i, f"{r.missing:.0f} ({r.percent:.1f}%)", va="center", fontsize=NOTE_SIZE)
ax.set_yticks(yp, [NAMES[c] for c in pv.index])
ax.set_xlim(0, pv["missing"].max() * 1.3)
ax.set_xlabel("Missing values (of 1,744 records)")
ax.legend(frameon=False, loc="lower right")
ax.set_title("Missing values per variable")
ax = axes[1]
counts = per_rec.value_counts().sort_index()
ax.bar(counts.index, counts.to_numpy(), color=BLUE)
for x, n in counts.items():
    ax.text(x, n + 10, f"{n}\n({100 * n / len(d):.0f}%)", ha="center", va="bottom", fontsize=NOTE_SIZE)
ax.set_xticks(counts.index)
ax.set_ylim(0, counts.max() * 1.25)
ax.set_xlabel("Missing predictor values in the record")
ax.set_ylabel("Records")
ax.set_title("Missing values per record (11 predictors)")
fig.tight_layout()
save(fig, "amount", "overview")

# 2. Where: pattern matrix (records sorted by pattern) and which gaps occur together
code = real.astype(int) * 2 + created.astype(int)  # 0 known, 1 created, 2 real
order = miss.astype(int).apply(lambda r: "".join(map(str, r)), axis=1).sort_values(ascending=False).index
fig, axes = plt.subplots(1, 2, figsize=(16, 7), gridspec_kw={"width_ratios": [1, 1.05]})
ax = axes[0]
cmap = matplotlib.colors.ListedColormap(["#F2F2F2", "#9AB3CF", DARK])
ax.imshow(code.loc[order].to_numpy(), aspect="auto", cmap=cmap, vmin=0, vmax=2, interpolation="nearest")
ax.set_xticks(range(len(PRED)), [NAMES[c] for c in PRED], rotation=40, ha="right")
ax.set_ylabel("Records (sorted by gap pattern)")
ax.set_title("Pattern of missing values (one row per record)")
ax.legend(handles=[Patch(color=DARK, label="real gap"), Patch(color="#9AB3CF", label="created gap"),
                   Patch(color="#F2F2F2", label="known")], frameon=False, loc="upper left",
          bbox_to_anchor=(0, -0.28), ncol=3)
co = miss.astype(float).corr()  # phi between missing flags
ax = axes[1]
im = ax.imshow(co.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
for i in range(len(PRED)):
    for j in range(len(PRED)):
        if i != j:
            ax.text(j, i, f"{co.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7.5)
ax.set_xticks(range(len(PRED)), [NAMES[c] for c in PRED], rotation=40, ha="right")
ax.set_yticks(range(len(PRED)), [NAMES[c] for c in PRED])
ax.spines[:].set_visible(False)
ax.set_title("Do gaps occur together? (phi between missing flags)")
fig.colorbar(im, ax=ax, shrink=0.75, label="phi (0 = independent)")
fig.tight_layout()
save(fig, "pattern", "overview")
co.round(3).to_csv(TABLES / "c4_missing_flags_phi.csv")
print("\nlargest phi between missing flags:",
      co.where(~np.eye(len(PRED), dtype=bool)).abs().stack().dropna().sort_values().iloc[-2:].round(3).to_dict())

# 3. Does a gap depend on the observed values? Missing flag of each predictor against every other variable
OTHER = PRED + ["injury", "inc_year"]
rng = np.random.default_rng(SEED)


def flag_vs_cat(flag, x, reps=2000):
    """Chi-square of a 0/1 flag against a category; permutation p if Cochran's rule fails; Cramer's V."""
    t = pd.crosstab(x, flag)
    if t.shape[0] < 2 or t.shape[1] < 2:
        return np.nan, np.nan, ""
    chi2, p, _, exp = stats.chi2_contingency(t, correction=False)
    v = np.sqrt(chi2 / t.to_numpy().sum())
    if (exp < 5).mean() > 0.2:
        codes = pd.factorize(x)[0]
        f = flag.to_numpy(dtype=float)
        n, share = np.bincount(codes), f.mean()
        stat = lambda z: (((np.bincount(codes, weights=z) - n * share) ** 2) / (n * share * (1 - share))).sum()
        p = (sum(stat(rng.permutation(f)) >= chi2 - 1e-9 for _ in range(reps)) + 1) / (reps + 1)
        return v, p, "permutation"
    return v, p, "chi-square"


def flag_vs_num(flag, x):
    """Welch t-test of a number between missing and known; point-biserial |r| as strength."""
    a, b = x[flag == 1], x[flag == 0]
    return abs(stats.pointbiserialr(flag, x).statistic), stats.ttest_ind(a, b, equal_var=False).pvalue, "Welch t"


rows = []
for c in PRED:
    for o in OTHER:
        if o == c:
            continue
        s = d[[o]].assign(flag=miss[c].astype(int))[d[o].notna()]
        if o in NUMS or o == "inc_year":
            strength, p, test = flag_vs_num(s["flag"], s[o].astype(float))
        else:
            strength, p, test = flag_vs_cat(s["flag"], s[o])
        rows.append({"missing_in": c, "against": o, "n": len(s), "strength": strength, "p_value": p, "test": test,
                     "real_gaps": int(real[c].sum()), "created_gaps": int(created[c].sum())})
tests = pd.DataFrame(rows)
tests.round(4).to_csv(TABLES / "c4_missing_flag_tests.csv", index=False)
n_sig = (tests["p_value"] < 0.05).sum()
print(f"\nmissing flag against observed variables: {len(tests)} tests, {n_sig} with p < 0.05 "
      f"({0.05 * len(tests):.1f} expected by chance)")
print(tests[tests["p_value"] < 0.05].sort_values("p_value").round(4)
      [["missing_in", "against", "strength", "p_value", "test", "real_gaps"]].to_string(index=False))

# Matrix figure: strength, with a dot where p < 0.05
Mx = tests.pivot(index="missing_in", columns="against", values="strength").loc[PRED, OTHER]
Mp = tests.pivot(index="missing_in", columns="against", values="p_value").loc[PRED, OTHER]
fig, ax = plt.subplots(figsize=(14, 8))
im = ax.imshow(Mx.to_numpy(dtype=float), cmap="Blues", vmin=0, vmax=0.3)
for i in range(Mx.shape[0]):
    for j in range(Mx.shape[1]):
        v, p = Mx.iloc[i, j], Mp.iloc[i, j]
        if pd.notna(v):
            ax.text(j, i, f"{v:.2f}" + ("*" if p < 0.05 else ""), ha="center", va="center", fontsize=8,
                    fontweight="bold" if p < 0.05 else "normal", color="white" if v > 0.2 else "black")
        else:
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color="#DDDDDD"))
ax.set_xticks(range(len(OTHER)), [NAMES[c] for c in OTHER], rotation=40, ha="right")
ax.set_yticks(range(len(PRED)), [f"missing in {NAMES[c]} ({real[c].sum()} real, {created[c].sum()} created)"
                                 for c in PRED])
ax.spines[:].set_visible(False)
fig.colorbar(im, ax=ax, shrink=0.7, label="Strength (Cramér's V or |point-biserial r|)")
ax.set_title(f"Does a gap depend on the other variables? (* p < 0.05: {n_sig} of {len(tests)} tests, "
             f"{0.05 * len(tests):.0f} expected by chance)\nrows: missing flag; columns: observed variable; "
             f"categories: chi-square or permutation, numbers: Welch t")
fig.tight_layout()
save(fig, "flag_vs_observed", "overview")

# Real gaps of partner contact areas against the crash partner (the one large real block)
fig, ax = plt.subplots(figsize=(10, 3.8))
g = d[d["crash_with"].notna()]
t = (pd.DataFrame({"partner": g["crash_with"], "real": real.loc[g.index, "n_cp_contact"],
                   "created": created.loc[g.index, "n_cp_contact"]})
     .groupby("partner")[["real", "created"]].agg(["sum", "size"]))
share_real = 100 * t[("real", "sum")] / t[("real", "size")]
share_created = 100 * t[("created", "sum")] / t[("real", "size")]
o = share_real.sort_values().index
yy = np.arange(len(o))
ax.barh(yy, share_real.loc[o], color=DARK, label="real gap")
ax.barh(yy, share_created.loc[o], left=share_real.loc[o], color="#9AB3CF", label="created gap")
for i, lv in zip(yy, o):
    ax.text(share_real[lv] + share_created[lv] + 1, i,
            f"{int(t.loc[lv, ('real', 'sum')])} real of {int(t.loc[lv, ('real', 'size')])}", va="center",
            fontsize=NOTE_SIZE)
ax.set_yticks(yy, o)
ax.set_xlim(0, 100)
ax.set_xlabel("Records with partner contact areas missing (%)")
ax.legend(frameon=False, loc="lower right")
ax.set_title("Real gaps in partner contact areas sit in 'other/unknown' partners (not MCAR: depends on the partner)")
fig.tight_layout()
save(fig, "partner_contact_by_partner", "variables")

# 4. Missingness and the outcome: injury share of complete records and of records with gaps
k = d[d["injury"].notna()]
y = (k["injury"] == "yes").astype(int)
groups = {"complete": per_rec.loc[k.index] == 0, "any gap": per_rec.loc[k.index] > 0,
          "a real gap": real.loc[k.index].any(axis=1), "only created gaps": created.loc[k.index].any(axis=1)
          & ~real.loc[k.index].any(axis=1)}
out_rows = []
for name, m in groups.items():
    lo, hi = wilson(y[m].sum(), m.sum())
    out_rows.append({"records": name, "n": int(m.sum()), "injured": int(y[m].sum()), "rate": y[m].mean(),
                     "ci_low": lo, "ci_high": hi})
out = pd.DataFrame(out_rows)
tab = pd.crosstab(per_rec.loc[k.index] > 0, y)
p_any = stats.chi2_contingency(tab, correction=False)[1]
out.round(4).to_csv(TABLES / "c4_injury_by_completeness.csv", index=False)
print("\ninjury share by completeness:\n" + out.round(3).to_string(index=False))
print(f"complete vs any gap: chi-square p = {p_any:.3f}")

fig, ax = plt.subplots(figsize=(10, 3.6))
yy = np.arange(len(out))[::-1]
ax.barh(yy, 100 * out["rate"], color=ORANGE, height=0.6)
ax.barh(yy, 100 * (1 - out["rate"]), left=100 * out["rate"], color=BLUE, height=0.6)
for i, r in zip(yy, out.itertuples()):
    ax.text(101.5, i, f"{r.rate:.1%} injured ({r.injured} of {r.n})", va="center", fontsize=NOTE_SIZE)
ax.axvline(100 * y.mean(), color="black", ls="--", lw=1)
ax.set_yticks(yy, out["records"])
ax.set_xlim(0, 140)
ax.set_xticks(range(0, 101, 20))
ax.spines["bottom"].set_bounds(0, 100)
ax.set_xlabel("Share of the group's records (%)")
ax.set_title(f"Injury share: complete records against records with gaps (chi-square p = {p_any:.2f})\n"
             f"orange: injured, blue: not injured; dashed: all records {y.mean():.1%}")
fig.tight_layout()
save(fig, "injury_by_completeness", "overview")
