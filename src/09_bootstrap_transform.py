"""Step D, part 3: can a transformation make the numeric variables normal, so a t-test could be used?

Transforms: log (speed only), Yeo-Johnson, and the Lambert W x Gaussian transform for heavy tails
(Goerg 2015), alone and after log for speed. The bootstrap, the main test, is in 08_confirmatory.py.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, special, stats

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()
k["y"] = (k["injury"] == "yes").astype(int)
moving = k[k["speed_mph"] > 0]
VARS = {"model year": (k, "model_year"), "hour": (k, "hour"), "speed of moving vehicles": (moving, "speed_mph")}


def w_delta(z, delta):
    """Back-transform of the heavy-tail Lambert W: removes tail weight delta from z."""
    if delta <= 0:
        return z
    return np.sign(z) * np.sqrt(np.real(special.lambertw(delta * z ** 2)) / delta)


def lambert_w(x, iters=100):
    """Lambert W x Gaussian, heavy-tail type, fitted by IGMM (kurtosis of the result set to 3)."""
    x = np.asarray(x, float)
    mu, sigma, delta = np.median(x), x.std(), 0.0
    for _ in range(iters):
        z = (x - mu) / sigma
        f = lambda dl: stats.kurtosis(w_delta(z, dl), fisher=False) - 3
        new = optimize.minimize_scalar(lambda dl: f(dl) ** 2, bounds=(0, 10), method="bounded").x if f(0) > 0 else 0.0
        u = w_delta(z, new) * sigma + mu
        mu, sigma, delta, done = u.mean(), u.std(), new, abs(new - delta) < 1e-7
        if done:
            break
    return w_delta((x - mu) / sigma, delta) * sigma + mu, delta


# One transform fitted on both groups together, then the normality and t-test checks again
rows = []
for name, (data, col) in VARS.items():
    x = data[col].astype(float)
    if col == "model_year":
        x = x - x.min()  # years since the oldest model; avoids overflow in Yeo-Johnson
    candidates = {"none": (x, np.nan), "Yeo-Johnson": (pd.Series(stats.yeojohnson(x)[0], index=x.index), np.nan)}
    lw, dl = lambert_w(x)
    candidates["Lambert W"] = (pd.Series(lw, index=x.index), dl)
    if col == "speed_mph":
        candidates["log"] = (np.log(x), np.nan)
        lw, dl = lambert_w(np.log(x))
        candidates["log, then Lambert W"] = (pd.Series(lw, index=x.index), dl)
    for tname, (z, dl) in candidates.items():
        g1, g0 = z[data["y"] == 1], z[data["y"] == 0]
        sw1, sw0 = stats.shapiro(g1).pvalue, stats.shapiro(g0).pvalue
        lev = stats.levene(g1, g0, center="median").pvalue
        welch = stats.ttest_ind(g1, g0, equal_var=False)
        rows.append({"variable": name, "transform": tname, "delta": dl,
                     "shapiro_p_injury": sw1, "shapiro_p_no_injury": sw0,
                     "skew_injury": g1.skew(), "skew_no_injury": g0.skew(),
                     "kurtosis_all": stats.kurtosis(z, fisher=False), "levene_p": lev,
                     "normal_both": sw1 > 0.05 and sw0 > 0.05, "welch_t": welch.statistic, "welch_p": welch.pvalue,
                     "distinct_values": int(z.nunique())})
tr = pd.DataFrame(rows)
tr.to_csv(TABLES / "09_transformations.csv", index=False)
pd.set_option("display.width", 240)
print(tr.round(4).to_string(index=False))

# Figure: Q-Q plots of moving speed after each transform, by group
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
x = moving["speed_mph"].astype(float)
forms = {"log": np.log(x), "Yeo-Johnson": pd.Series(stats.yeojohnson(x)[0], index=x.index),
         "log + Lambert W": pd.Series(lambert_w(np.log(x))[0], index=x.index)}
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2))
for j, (tname, z) in enumerate(forms.items()):
    for i, (grp, label, color) in enumerate([(0, "no injury", "#4C78A8"), (1, "injury", "#F58518")]):
        v = z[moving["y"] == grp]
        q, obs = stats.probplot(v, dist="norm", fit=False)
        line = np.polyfit(np.percentile(q, [25, 75]), np.percentile(obs, [25, 75]), 1)
        ax = axes[i, j]
        ax.scatter(q, obs, s=4, alpha=0.4, color=color)
        ax.plot(q, np.polyval(line, q), color="grey", lw=0.8)
        ax.set_title(f"{tname} speed, {label} (n = {len(v)})", fontsize=7)
        ax.set_xlabel("Normal quantile", fontsize=6.5)
fig.tight_layout()
fig.savefig(FIG / "09_qq_speed_transformed.pdf")
fig.savefig(FIG / "09_qq_speed_transformed.png", dpi=200)
