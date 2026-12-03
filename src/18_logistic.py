"""Step F, part 1: base logistic regression on the training set and its assumption checks."""
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix
from scipy import stats
from statsmodels.tools.sm_exceptions import ConvergenceWarning

from eda_tools import wilson
from feature_tools import design, gvif, references
from model_tools import ALL, CAND, SELECTED, prepare

# Plain ML on the all-features set does not converge: backing/parking has no injury (separation, see the Firth fit)
warnings.filterwarnings("ignore", category=ConvergenceWarning)
np.seterr(over="ignore")
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = prepare(d[d["split"] == "train"].reset_index(drop=True))
y = tr["y"].to_numpy()
refs = references(tr)
SEL_E = [c if c != "areas_group" else "total_areas" for c in SELECTED]  # step E form, before the linearity fix


def logit(x, yy=None):
    yy = y if yy is None else yy
    return sm.Logit(yy, sm.add_constant(x, has_constant="add")).fit(disp=0, method="newton", maxiter=200)


def firth(x, iters=100):
    """Firth's penalized likelihood logistic regression (Newton steps with the hat-matrix adjustment)."""
    xx = sm.add_constant(x, has_constant="add").to_numpy()
    b = np.zeros(xx.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-xx @ b))
        w = p * (1 - p)
        inv = np.linalg.inv(xx.T @ (xx * w[:, None]))
        xw = xx * np.sqrt(w)[:, None]
        h = np.einsum("ij,jk,ik->i", xw, inv, xw)
        step = inv @ (xx.T @ (y - p + h * (0.5 - p)))
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return pd.Series(b, index=["const"] + list(x.columns)), np.sqrt(np.diag(inv))


# 1. Linearity of the log-odds for the numeric inputs (step E form of each set)
lin = []
x_sel_e, x_all_e = design(tr, SEL_E, refs), design(tr, CAND, refs)
m_sel_e, m_all_e = logit(x_sel_e), logit(x_all_e)
for c in ["total_areas", "vehicle_age", "hour_sin", "ads_areas_band"]:
    base_x, base_m = (x_sel_e, m_sel_e) if c in SEL_E else (x_all_e, m_all_e)
    v = tr[c]
    row = {"feature": c, "distinct_values": v.nunique(), "model": "selected" if c in SEL_E else "all"}
    if c != "hour_sin":  # Box-Tidwell needs a positive variable: shifted to start at 1
        s = v - v.min() + 1
        row["box_tidwell_p"] = logit(base_x.assign(bt=s * np.log(s))).pvalues["bt"]
        # few distinct values: linear term against one dummy per value (values with < 20 records merged inward)
        counts = v.value_counts().sort_index()
        lo, hi = counts.index.min(), counts.index.max()
        while counts.get(lo, 0) < 20:
            lo += 1
        while counts.get(hi, 0) < 20:
            hi -= 1
        grp = v.clip(lo, hi).astype(int).astype(str)
        dummies = pd.get_dummies(grp, prefix=c, drop_first=True, dtype=float)
        fac = logit(pd.concat([base_x.drop(columns=[c]), dummies], axis=1))
        row.update({"groups": f"{lo} or less to {hi} or more", "lr": 2 * (fac.llf - base_m.llf),
                    "df": dummies.shape[1] - 1, "aic_linear": base_m.aic, "aic_alternative": fac.aic})
    else:  # continuous: natural cubic spline with 3 df against the linear term
        sp = pd.DataFrame(np.asarray(dmatrix("cr(v, df=3) - 1", {"v": v})), columns=["s1", "s2", "s3"])
        fsp = logit(pd.concat([base_x.drop(columns=[c]), sp], axis=1))
        row.update({"groups": "spline, 3 df", "lr": 2 * (fsp.llf - base_m.llf), "df": 2,
                    "aic_linear": base_m.aic, "aic_alternative": fsp.aic})
    row["p"] = stats.chi2.sf(row["lr"], row["df"]) if row["df"] > 0 else np.nan
    row["linear_ok"] = not (row["p"] < 0.05)
    lin.append(row)
lin = pd.DataFrame(lin)
lin.to_csv(TABLES / "18_linearity.csv", index=False)
print(lin.round(4).to_string())

# 2. Final fits: contact areas as 3 bands (0-1, 2, 3+), as the linearity check requires
fits, rows = {}, []
for name, cols in {"selected": SELECTED, "all": ALL}.items():
    x = design(tr, cols, refs)
    m = logit(x)
    fits[name] = (x, m)
    ci = m.conf_int()
    for term in m.params.index:
        rows.append({"set": name, "term": term, "coef": m.params[term], "se": m.bse[term], "p": m.pvalues[term],
                     "odds_ratio": np.exp(m.params[term]), "or_low": np.exp(ci.loc[term, 0]),
                     "or_high": np.exp(ci.loc[term, 1])})
    print(f"{name}: {x.shape[1]} columns, AIC {m.aic:.1f}, pseudo R2 {m.prsquared:.3f}, LR p {m.llr_pvalue:.2g}")
ors = pd.DataFrame(rows)
ors.to_csv(TABLES / "18_odds_ratios.csv", index=False)
x_sel, m_sel = fits["selected"]
print(ors[ors["set"] == "selected"].round(3).to_string())
print(f"AIC selected: step E form {m_sel_e.aic:.1f}, with bands {m_sel.aic:.1f}")
pd.DataFrame([{"set": "selected", "aic_linear_areas": m_sel_e.aic, "aic_banded_areas": m_sel.aic},
              {"set": "all", "aic_linear_areas": m_all_e.aic, "aic_banded_areas": fits["all"][1].aic}]).to_csv(
    TABLES / "18_aic_bands.csv", index=False)

# 3. Separation: levels with no injury or no non-injury; Firth fit next to the plain fit
sep = []
for c in dict.fromkeys(SELECTED + ALL):
    for lv, g in tr.groupby(c):
        sep.append({"feature": c, "level": lv, "records": len(g), "injuries": int(g["y"].sum()),
                    "zero_cell": g["y"].sum() in (0, len(g))})
sep = pd.DataFrame(sep)
sep.to_csv(TABLES / "18_separation.csv", index=False)
print("levels with a zero cell:", sep.loc[sep["zero_cell"], ["feature", "level", "records"]].values.tolist())
firth_rows = []
for name, (x, m) in fits.items():  # the all-features set has a level with no injury: plain ML diverges
    fb, fse = firth(x)
    firth_rows.append(pd.DataFrame({"set": name, "term": fb.index, "coef_plain": m.params.values,
                                    "se_plain": m.bse.values, "or_firth": np.exp(fb.values), "se_firth": fse,
                                    "or_firth_low": np.exp(fb.values - 1.96 * fse),
                                    "or_firth_high": np.exp(fb.values + 1.96 * fse)}))
firth_tab = pd.concat(firth_rows)
firth_tab.to_csv(TABLES / "18_firth.csv", index=False)
print(firth_tab.round(3).to_string())

# 4. Collinearity (GVIF) of the selected set
gvif(x_sel).to_csv(TABLES / "18_gvif.csv", index=False)
print(gvif(x_sel).round(2).to_string())

# 5. Influence. Cook's distance > 4/n is a rule for linear regression; with 10% injuries it flags most
# injuries. Leaving out the top records is no help either: they are the few injuries in low-risk groups, and
# without them those groups have no injury at all (separation). So single-record changes (DFBETAS, in SE) are used.
glm = sm.GLM(y, sm.add_constant(x_sel), family=sm.families.Binomial()).fit()
infl = glm.get_influence()
cook, hat = infl.cooks_distance[0], infl.hat_matrix_diag
dfb = pd.DataFrame(infl.dfbetas, columns=glm.params.index)
top = np.argsort(cook)[::-1][: int(np.ceil(0.01 * len(y)))]
infl_tab = pd.DataFrame({"term": glm.params.index, "odds_ratio": np.exp(glm.params.values),
                         "max_abs_dfbetas": dfb.abs().max().values,
                         "records_dfbetas_above_1": (dfb.abs() > 1).sum().values})
infl_tab.to_csv(TABLES / "18_influence.csv", index=False)
big = dfb.abs().max(axis=1) > 1
summary = {"records": len(y), "cook_above_4_over_n": int((cook > 4 / len(y)).sum()),
           "injuries_among_them": int(y[cook > 4 / len(y)].sum()), "cook_above_0_5": int((cook > 0.5).sum()),
           "max_cook": cook.max(), "max_leverage": hat.max(), "mean_leverage": hat.mean(),
           "top_1pct": len(top), "injuries_in_top_1pct": int(y[top].sum()),
           "partners_in_top_1pct": "; ".join(f"{k} {v}" for k, v in tr.loc[top, "crash_with"].value_counts().items()),
           "records_dfbetas_above_1": int(big.sum()),
           "which": "; ".join(f"{r.crash_with}, injury {r.y}" for r in tr[big].itertuples())}
pd.DataFrame([summary]).to_csv(TABLES / "18_influence_summary.csv", index=False)
print(summary)
print(infl_tab.round(3).to_string())

# 6. Goodness of fit: Hosmer-Lemeshow (10 groups) and Stukel's test
fit_rows = []
for name, (x, m) in fits.items():
    p = pd.Series(m.predict(sm.add_constant(x, has_constant="add")))
    grp = pd.qcut(p.rank(method="first"), 10, labels=False)
    obs, exp_, n = pd.Series(y).groupby(grp).sum(), p.groupby(grp).sum(), p.groupby(grp).size()
    hl = (((obs - exp_) ** 2) / (exp_ * (1 - exp_ / n))).sum()
    eta = np.log(p / (1 - p))
    extra = x.assign(za=(0.5 * eta ** 2 * (p >= 0.5)).to_numpy(), zb=(-0.5 * eta ** 2 * (p < 0.5)).to_numpy())
    st = logit(extra)
    fit_rows.append({"set": name, "hosmer_lemeshow": hl, "hl_df": 8, "hl_p": stats.chi2.sf(hl, 8),
                     "stukel_lr": 2 * (st.llf - m.llf), "stukel_df": 2,
                     "stukel_p": stats.chi2.sf(2 * (st.llf - m.llf), 2), "max_fitted": p.max()})
fit_tab = pd.DataFrame(fit_rows)
fit_tab.to_csv(TABLES / "18_fit.csv", index=False)
print(fit_tab.round(4).to_string())

# 7. Comparison with the one-at-a-time odds ratios of steps D and E
sel = ors[ors["set"] == "selected"].set_index("term")
d_tests = pd.read_csv(TABLES / "08_tests.csv").set_index("question")
crude_3 = tr.groupby(tr["areas_group"] == "3+")["y"].agg(["sum", "size"])
a, b = crude_3.loc[True, "sum"], crude_3.loc[True, "size"] - crude_3.loc[True, "sum"]
c_, d_ = crude_3.loc[False, "sum"], crude_3.loc[False, "size"] - crude_3.loc[False, "sum"]
comp = pd.DataFrame([
    {"finding": "vulnerable road user", "one_at_a_time": d_tests.loc["vulnerable road user against other partners", "effect"],
     "source": "step D, against all other partners", "model": sel.loc["crash_with=Vulnerable road user", "odds_ratio"],
     "model_reference": "light vehicle"},
    {"finding": "parking", "one_at_a_time": d_tests.loc["parking (lot or garage) against other roads", "effect"],
     "source": "step D", "model": sel.loc["road_group=Parking", "odds_ratio"], "model_reference": "street/other"},
    {"finding": "night", "one_at_a_time": pd.read_csv(TABLES / "14_night_archive.csv").loc[0, "effect"],
     "source": "step E, training set", "model": sel.loc["night", "odds_ratio"], "model_reference": "day"},
    {"finding": "3+ contact areas", "one_at_a_time": a * d_ / (b * c_), "source": "training set, against 0-2",
     "model": sel.loc["areas_group=3+", "odds_ratio"], "model_reference": "2 areas"}])
comp.to_csv(TABLES / "18_compare_eda.csv", index=False)
print(comp.round(3).to_string())

# Figure: empirical logit by value, with a weighted straight line
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 3, figsize=(8, 2.5))
for ax, (c, label) in zip(axes, [("total_areas", "total contact areas"), ("vehicle_age", "vehicle age (years)"),
                                 ("hour", "hour of day")]):
    v = tr[c].clip(*np.percentile(tr[c], [1, 99]))
    pts = []
    for val, gg in tr.groupby(v):
        k, n = gg["y"].sum(), len(gg)
        lo, hi = wilson(k, n)
        q = (k + 0.5) / (n + 1)  # empirical logit with 0.5 added
        pts.append((val, np.log(q / (1 - q)), np.log(max(lo, 1e-3) / (1 - max(lo, 1e-3))), np.log(hi / (1 - hi)), n))
    r = np.array(pts)
    ax.errorbar(r[:, 0], r[:, 1], yerr=[r[:, 1] - r[:, 2], r[:, 3] - r[:, 1]], fmt="o", ms=3, color="#2a6f97",
                ecolor="#8fb8d0")
    b_ = np.polyfit(r[:, 0], r[:, 1], 1, w=np.sqrt(r[:, 4]))
    ax.plot(r[:, 0], np.polyval(b_, r[:, 0]), color="grey", lw=0.8, ls="--")
    ax.set(xlabel=label, ylabel="log-odds of injury" if c == "total_areas" else "")
    ax.set_ylim(-5, 1)
fig.tight_layout()
fig.savefig(FIG / "18_linearity.pdf")
fig.savefig(FIG / "18_linearity.png", dpi=200)
