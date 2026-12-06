"""Step 5a2: (1) does the central limit theorem hold for our groups, (2) can a transform give equal
variance and normality? Imputed set 1. Tables 5a2_*.csv, figure step5_tests/5a2_clt.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.oneway import anova_oneway

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "step5_tests"
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11,
                     "figure.titlesize": 12})
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#888888"
rng = np.random.default_rng(411)

d = pd.read_csv(DATA / "sgo_ads_imputed_current.csv", keep_default_na=False, na_values=[""])
d = d[d.injury.notna()].copy()
d["y"] = (d.injury == "yes").astype(int)
d["road4"] = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]), "other")
d["age"] = 2026 - d.model_year.astype(float)  # vehicle age, 0 = newest
d["moving"] = d.speed_mph.where(d.speed_mph > 0)

# ---------- 1. transforms ----------
def boxcox(v):
    return pd.Series(stats.boxcox(v + 1)[0], index=v.index)


def yj(v):
    return pd.Series(stats.yeojohnson(v)[0], index=v.index)


def inv_normal(v):  # rank-based normal scores
    return pd.Series(stats.norm.ppf((v.rank(method="average") - 0.5) / len(v)), index=v.index)


TF = {"none": lambda v: v, "sqrt": np.sqrt, "log(x+1)": np.log1p, "cube root": np.cbrt,
      "1/(x+1)": lambda v: 1 / (v + 1), "arcsinh": np.arcsinh, "Box-Cox": boxcox, "Yeo-Johnson": yj,
      "normal scores": inv_normal}


def tf_rows(question, var, groups: dict):
    rows = []
    for name, f in TF.items():
        try:
            pooled = pd.concat([v.dropna() for v in groups.values()])  # one lambda / rank for all groups
            tp = pd.Series(f(pooled), index=pooled.index, dtype=float)
            g = {k: tp.loc[v.dropna().index] for k, v in groups.items()}
        except Exception as e:  # transform not defined
            continue
        vals = [v.values for v in g.values()]
        if not all(np.isfinite(x).all() for x in vals):
            continue
        allv = np.concatenate(vals)
        w = stats.shapiro(rng.choice(allv, 4999, replace=len(allv) < 4999)).statistic
        sds = [np.std(x, ddof=1) for x in vals]
        rows.append({"question": question, "variable": var, "transform": name,
                     "skewness (worst group)": max(abs(stats.skew(x)) for x in vals),
                     "Shapiro W (all groups pooled)": w,
                     "Levene p": stats.levene(*vals, center="median").pvalue, "SD ratio": max(sds) / min(sds)})
    return rows


inj = {"injured": d.loc[d.y == 1, "age"], "not injured": d.loc[d.y == 0, "age"]}
spd = {"injured": d.loc[d.y == 1, "speed_mph"], "not injured": d.loc[d.y == 0, "speed_mph"]}
mov = {g: v.moving.dropna() for g, v in d.groupby("road4")}
tf = pd.DataFrame(tf_rows("Q4", "vehicle age (2026 - model year)", inj) + tf_rows("Q5a", "speed (mph)", spd)
                  + tf_rows("Q5b", "moving speed (mph) by road", mov))
tf.round(4).to_csv(TABLES / "5a2_transforms.csv", index=False)


# ---------- 2. central limit theorem ----------
def welch_t(a, b):
    """Welch t for rows of a and b (simulations x n)."""
    va, vb = a.var(axis=1, ddof=1) / a.shape[1], b.var(axis=1, ddof=1) / b.shape[1]
    t = (a.mean(axis=1) - b.mean(axis=1)) / np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (a.shape[1] - 1) + vb ** 2 / (b.shape[1] - 1))
    return t, df


def two_group(name, a, b, sims=10000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ca, cb = a - a.mean(), b - b.mean()  # H0 true: equal means, shapes kept
    ra = rng.choice(ca, (sims, len(ca)))
    rb = rng.choice(cb, (sims, len(cb)))
    t, df = welch_t(ra, rb)
    p = 2 * stats.t.sf(np.abs(t), df)
    # bootstrap mean difference around the observed one
    ba = rng.choice(a, (sims, len(a))).mean(axis=1)
    bb = rng.choice(b, (sims, len(b))).mean(axis=1)
    diff = ba - bb
    return {"test": name, "n1": len(a), "n2": len(b), "type I error (5% test)": (p < 0.05).mean(),
            "skew of bootstrap mean difference": stats.skew(diff),
            "Shapiro W of bootstrap mean difference": stats.shapiro(diff[:4999]).statistic}, diff


def anova_null(name, groups: dict, sims=3000):
    cen = [np.asarray(v, float) - np.mean(v) for v in groups.values()]
    rej_w = rej_f = 0
    for _ in range(sims):
        s = [rng.choice(c, len(c)) for c in cen]
        rej_w += anova_oneway(s, use_var="unequal", welch_correction=True).pvalue < 0.05
        rej_f += anova_oneway(s, use_var="equal").pvalue < 0.05
    small = min(groups.values(), key=len).astype(float).values
    bm = rng.choice(small, (5000, len(small))).mean(axis=1)
    return {"test": name, "n1": "/".join(str(len(v)) for v in groups.values()), "n2": "",
            "type I error (5% test)": rej_w / sims, "type I error, ordinary F": rej_f / sims,
            "skew of bootstrap mean difference": stats.skew(bm),
            "Shapiro W of bootstrap mean difference": stats.shapiro(bm).statistic}, bm


rows, plots = [], {}
r, plots["Q4 age: mean difference"] = two_group("Q4 vehicle age, Welch t (raw)", inj["injured"], inj["not injured"]); rows.append(r)
r, _ = two_group("Q4 vehicle age, Welch t (log(x+1))", np.log1p(inj["injured"]), np.log1p(inj["not injured"])); rows.append(r)
r, plots["Q5a speed: mean difference"] = two_group("Q5a speed, Welch t (raw)", spd["injured"], spd["not injured"]); rows.append(r)
r, _ = two_group("Q5a speed, Welch t (log(x+1))", np.log1p(spd["injured"]), np.log1p(spd["not injured"])); rows.append(r)
r, plots["Q5b: mean of smallest group (n = 43)"] = anova_null("Q5b moving speed, Welch ANOVA (raw)", mov); rows.append(r)
r, _ = anova_null("Q5b moving speed, Welch ANOVA (log)", {k: np.log(v) for k, v in mov.items()}); rows.append(r)
clt = pd.DataFrame(rows)
clt.round(4).to_csv(TABLES / "5a2_clt.csv", index=False)

# ---------- figure ----------
fig, axes = plt.subplots(1, 4, figsize=(15, 3.8))
for ax, (title, v) in zip(axes, plots.items()):
    (osm, osr), (sl, ic, _) = stats.probplot(v, dist="norm")
    ax.plot(osm, osr, ".", ms=2, color=BLUE); ax.plot(osm, sl * osm + ic, color=GREY, lw=1)
    ax.set_title(title); ax.set_xlabel("normal quantiles"); ax.set_ylabel("bootstrap values")
ax = axes[3]
labels = [t.replace(", Welch", "\nWelch") for t in clt.test]
ax.barh(range(len(clt)), clt["type I error (5% test)"], color=[BLUE if "raw" in t else ORANGE for t in clt.test])
ax.axvline(0.05, color="k", lw=1); ax.set_yticks(range(len(clt))); ax.set_yticklabels(labels, fontsize=8.5)
ax.set_xlim(0, 0.12); ax.set_xlabel("rejection rate when H0 is true"); ax.set_title("Type I error (aim 0.05)"); ax.invert_yaxis()
fig.suptitle("Central limit theorem check: bootstrap means and simulated type I error")
fig.tight_layout(); fig.savefig(FIG / "5a2_clt.png", dpi=150); plt.close(fig)

pd.set_option("display.width", 220, "display.max_columns", 20)
print(tf.round(3).to_string()); print(clt.round(3).to_string())
