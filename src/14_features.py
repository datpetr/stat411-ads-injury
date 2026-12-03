"""Step E, part 1: train/test split, new features and EDA on them (training set only)."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import train_test_split
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.multitest import multipletests

from confirm_tests import ROAD_GROUPS, chi_square_groups, two_groups, welch
from eda_tools import wilson
from feature_tools import BINARY, FEATURES, NOMINAL, NUMERIC, ORDINAL, design, gvif, lr_add, references

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
SEED, MIN_LEVEL = 411, 10  # levels with fewer training records are merged into "other"

MOVEMENT = {"Stopped": "stopped/parked", "Parked": "stopped/parked", "Proceeding Straight": "straight",
            "Making Left Turn": "turning", "Making Right Turn": "turning", "Making U-Turn": "turning",
            "Changing Lanes": "lane change/merge", "Passing": "lane change/merge", "Merging": "lane change/merge",
            "Entering Traffic": "lane change/merge", "Backing": "backing/parking",
            "Parking Maneuver": "backing/parking", "Other, see Narrative": "other",
            "Lane / Road Departure": "other"}

d = pd.read_csv(ROOT / "data/processed/sgo_ads_imputed_current.csv", keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()  # 28 unknown outcomes left out (decision 0.4)
k["y"] = (k["injury"] == "yes").astype(int)

# Split first: everything that learns from the data uses the training part only.
train_idx, test_idx = train_test_split(k.index, test_size=0.2, stratify=k["y"], random_state=SEED)
k["split"] = "train"
k.loc[test_idx, "split"] = "test"

# New features
k["stopped"] = (k["speed_mph"] == 0).astype(int)
k["log_speed"] = np.log1p(k["speed_mph"])
k["vru"] = (k["crash_with"] == "Vulnerable road user").astype(int)  # one dummy of crash_with
k["road_group"] = k["roadway_type"].replace(ROAD_GROUPS)
k["movement_group"] = k["sv_movement"].map(MOVEMENT)
k["ads_areas_band"] = k["n_sv_contact"].clip(upper=2)
k["cp_areas_band"] = k["n_cp_contact"].clip(upper=2)
k["total_areas"] = k["n_sv_contact"] + k["n_cp_contact"]
k["no_partner_contact"] = (k["n_cp_contact"] == 0).astype(int)
k["night"] = ((k["hour"] >= 20) | (k["hour"] <= 5)).astype(int)
k["hour_sin"], k["hour_cos"] = np.sin(2 * np.pi * k["hour"] / 24), np.cos(2 * np.pi * k["hour"] / 24)
k["vehicle_age"] = k["inc_year"] - k["model_year"]
k["operator_present"] = (k["operator_type"] != "None").astype(int)  # remote alone has 7 records: one flag
k["company_group"] = k["reporting_entity"].map({"Waymo LLC": "Waymo", "Zoox, Inc.": "Zoox"}).fillna("other")

# Rare levels merged by training counts, then applied to the test set
merged = []
for col in NOMINAL:
    counts = k.loc[k["split"] == "train", col].value_counts()
    rare = counts[counts < MIN_LEVEL].index.tolist()
    if rare:
        k[col] = k[col].where(~k[col].isin(rare), "other")
    merged.append({"feature": col, "levels": k[col].nunique(), "merged_into_other": ", ".join(rare)})

keep =["report_id", "reporting_entity", "injury", "y", "split", "crash_with", "speed_mph", "hour",
        "model_year", "vru"] + [c for c in FEATURES if c not in ("crash_with",)]
k[keep].to_csv(ROOT / "data/processed/sgo_ads_features.csv", index=False)
pd.DataFrame(merged).to_csv(TABLES / "14_levels.csv", index=False)
tr = k[k["split"] == "train"].copy()
print(f"train {len(tr)} ({tr['y'].sum()} injuries), test {len(k) - len(tr)} ({k['y'].sum() - tr['y'].sum()})")


def gamma(x, y):
    """Goodman-Kruskal gamma from concordant and discordant pairs of a table."""
    t = pd.crosstab(x, y).to_numpy()
    c = dis = 0
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            c += t[i, j] * t[i + 1:, j + 1:].sum()
            dis += t[i, j] * t[i + 1:, :j].sum()
    return (c - dis) / (c + dis)


# EDA tests on the training set, with the step D rules
rng = np.random.default_rng(SEED)
rows = []
for col in NOMINAL:
    r = chi_square_groups(tr, col, rng)
    rows.append({"feature": col, "scale": "nominal", **r})
for col in BINARY:
    r = two_groups(tr, tr[col] == 1)
    r.pop("table")
    phi = stats.chi2_contingency(pd.crosstab(tr[col], tr["y"]), correction=False)[0] / len(tr)
    rows.append({"feature": col, "scale": "binary", **r, "phi": np.sqrt(phi)})
for col in ORDINAL:
    r = chi_square_groups(tr, col, rng)
    rows.append({"feature": col, "scale": "ordinal", **r, "gamma": gamma(tr[col], tr["y"]),
                 "somers_d": stats.somersd(tr[col], tr["y"]).statistic})
for col in NUMERIC:
    g1, g0 = tr.loc[tr["y"] == 1, col], tr.loc[tr["y"] == 0, col]
    r = welch(tr, col)
    rows.append({"feature": col, "scale": "numeric", **r, "levene_p": stats.levene(g1, g0).pvalue,
                 "sd_injury": g1.std(), "sd_no_injury": g0.std()})
eda = pd.DataFrame(rows)
eda["p_holm"] = multipletests(eda["p"], method="holm")[1]
eda.to_csv(TABLES / "14_feature_tests.csv", index=False)
print(eda[["feature", "test", "p", "p_holm", "effect", "measure"]].round(4).to_string())

# Injury rate per level with Wilson intervals
rate_rows = []
for col in NOMINAL + BINARY + ORDINAL:
    for level, g in tr.groupby(col):
        lo, hi = wilson(g["y"].sum(), len(g))
        rate_rows.append({"feature": col, "level": str(level), "records": len(g), "injuries": int(g["y"].sum()),
                          "rate": g["y"].mean(), "ci_low": lo, "ci_high": hi})
rates = pd.DataFrame(rate_rows)
rates.to_csv(TABLES / "14_rates.csv", index=False)


def eta(cat, num):
    """Correlation ratio: share of the numeric variance explained by the groups, square-rooted."""
    m = num.mean()
    between = sum(len(g) * (g.mean() - m) ** 2 for _, g in num.groupby(cat))
    return np.sqrt(between / ((num - m) ** 2).sum())


def cramers_v(a, b):
    t = pd.crosstab(a, b)
    chi2 = stats.chi2_contingency(t, correction=False)[0]
    return np.sqrt(chi2 / (t.to_numpy().sum() * (min(t.shape) - 1)))


# Redundancy: V between nominal, eta nominal-numeric, |Spearman| between the rest
ordered = BINARY + ORDINAL + NUMERIC
assoc = pd.DataFrame(np.eye(len(FEATURES)), index=FEATURES, columns=FEATURES)
for i, a in enumerate(FEATURES):
    for b in FEATURES[i + 1:]:
        if a in NOMINAL and b in NOMINAL:
            v, how = cramers_v(tr[a], tr[b]), "Cramer's V"
        elif a in NOMINAL or b in NOMINAL:
            cat, num = (a, b) if a in NOMINAL else (b, a)
            v, how = eta(tr[cat], tr[num].astype(float)), "eta"
        else:
            v, how = abs(stats.spearmanr(tr[a], tr[b]).statistic), "|Spearman|"
        assoc.loc[a, b] = assoc.loc[b, a] = v
assoc.round(3).to_csv(TABLES / "14_feature_association.csv")

# Pairs above 0.7: likelihood-ratio test of each feature given the other.
# A feature that adds nothing (p >= 0.05) given its partner is dropped; if both add nothing,
# the one with the weaker link to injury goes; if both add something, both stay.
refs = references(tr)
p_of = eda.set_index("feature")["p"]
pairs, dropped = [], []
for i, a in enumerate(FEATURES):
    for b in FEATURES[i + 1:]:
        if assoc.loc[a, b] <= 0.7:
            continue
        xa, xb = design(tr, [a], refs), design(tr, [b], refs)
        pa_given_b, pb_given_a = lr_add(tr["y"], xb, xa), lr_add(tr["y"], xa, xb)
        if pa_given_b >= 0.05 and pb_given_a >= 0.05:
            drop = a if p_of[a] > p_of[b] else b
        elif pa_given_b >= 0.05:
            drop = a
        elif pb_given_a >= 0.05:
            drop = b
        else:
            drop = ""
        pairs.append({"feature_a": a, "feature_b": b, "association": assoc.loc[a, b],
                      "p_a_given_b": pa_given_b, "p_b_given_a": pb_given_a, "drop": drop})
pairs = pd.DataFrame(pairs)
for _, r in pairs.sort_values("association", ascending=False).iterrows():
    if r["drop"] and r["feature_a"] not in dropped and r["feature_b"] not in dropped:
        dropped.append(r["drop"])
pairs["dropped"] = pairs["drop"].isin(dropped) & (pairs["drop"] != "")
pairs.to_csv(TABLES / "14_redundant_pairs.csv", index=False)
print(pairs.round(4).to_string())

# Generalized VIF on the remaining design (most common level as reference)
cand = [c for c in FEATURES if c not in dropped]
vif = gvif(design(tr, cand, refs))
vif.to_csv(TABLES / "14_vif.csv", index=False)
print(vif.round(2).to_string())
pd.Series(cand, name="feature").to_csv(TABLES / "14_candidates.csv", index=False)
print("dropped for redundancy:", dropped, "| GVIF^(1/2df) > sqrt(5):",
      vif.loc[vif["gvif_adj"] > np.sqrt(5), "feature"].tolist())

# Simpson's check by company group for the binary and ordinal features that pass Holm
simpson = []
for col in BINARY + ORDINAL:
    if col == "operator_present" or eda.set_index("feature").loc[col, "p_holm"] >= 0.05:
        continue
    flag = tr[col] >= (1 if col in BINARY else 2)
    tabs = []
    for comp, g in tr.groupby("company_group"):
        f = flag[g.index]
        t = np.array([[(f & (g["y"] == 1)).sum(), (f & (g["y"] == 0)).sum()],
                      [(~f & (g["y"] == 1)).sum(), (~f & (g["y"] == 0)).sum()]], dtype=float)
        if (t.sum(axis=1) > 0).all():
            tabs.append(t + 0.5 * (t.min() == 0))
    st = StratifiedTable(tabs)
    crude = two_groups(tr, flag)["effect"]
    simpson.append({"feature": col if col in BINARY else f"{col} 2+", "crude_or": crude,
                    "mh_or": st.oddsratio_pooled, "mh_low": st.oddsratio_pooled_confint()[0],
                    "mh_high": st.oddsratio_pooled_confint()[1], "breslow_day_p": st.test_equal_odds().pvalue,
                    "reversal": np.sign(np.log(crude)) != np.sign(np.log(st.oddsratio_pooled))})
pd.DataFrame(simpson).to_csv(TABLES / "14_simpson.csv", index=False)
print(pd.DataFrame(simpson).round(3).to_string())

# Night was found by exploring the training data, so it is checked on the archive file (independent records)
arc = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_archive.csv", keep_default_na=False, na_values=[""])
arc = arc.dropna(subset=["injury", "hour"]).copy()
arc["y"] = (arc["injury"] == "yes").astype(int)
night_rows = []
for name, data in [("current, training set", tr), ("archive file", arc)]:
    r = two_groups(data, (data["hour"] >= 20) | (data["hour"] <= 5))
    r.pop("table")
    night_rows.append({"data": name, **r})
pd.DataFrame(night_rows).to_csv(TABLES / "14_night_archive.csv", index=False)
print(pd.DataFrame(night_rows)[["data", "test", "p", "effect", "effect_low", "effect_high", "n"]].round(3))

# Figures
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
show = NOMINAL + BINARY + ORDINAL
fig, axes = plt.subplots(2, 5, figsize=(11, 4.6))
base = tr["y"].mean()
for ax, col in zip(axes.flat, show):
    r = rates[rates["feature"] == col]
    pos = np.arange(len(r))
    ax.errorbar(r["rate"], pos, xerr=[r["rate"] - r["ci_low"], r["ci_high"] - r["rate"]], fmt="o", ms=3,
                color="#2a6f97", ecolor="#8fb8d0")
    ax.set_yticks(pos, [f"{lv} ({n})" for lv, n in zip(r["level"], r["records"])])
    ax.axvline(base, color="grey", lw=0.6, ls="--")
    ax.set_title(col, fontsize=8)
    ax.set_xlim(0, 0.7)
for ax in axes.flat[len(show):]:
    ax.axis("off")
fig.supxlabel("Injury share with 95% Wilson interval (training set; dashed: overall)")
fig.tight_layout()
fig.savefig(FIG / "14_feature_rates.pdf")
fig.savefig(FIG / "14_feature_rates.png", dpi=200)

fig, axes = plt.subplots(1, 3, figsize=(8, 2.6))
jit = np.random.default_rng(SEED)
for ax, col in zip(axes, ["log_speed", "vehicle_age", "total_areas"]):
    data = [tr.loc[tr["y"] == v, col] for v in (0, 1)]
    ax.boxplot(data, tick_labels=["no injury", "injury"], showfliers=False, widths=0.5)
    for i, v in enumerate(data):
        ax.scatter(i + 1 + jit.uniform(-0.18, 0.18, len(v)), v + jit.uniform(-0.15, 0.15, len(v)) * (col != "log_speed"),
                   s=2, alpha=0.25, color="#2a6f97")
    ax.set_title(col)
fig.tight_layout()
fig.savefig(FIG / "14_boxplots.pdf")
fig.savefig(FIG / "14_boxplots.png", dpi=200)
