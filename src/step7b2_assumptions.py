"""Step 7.3: assumption checks of the logistic model and their fixes (Firth for separation).

Tables 7b_separation.csv, 7b_odds_ratios_firth.csv, 7b_lr_firth.csv, 7b_linearity.csv, 7b_influence.csv, 7b_fit.csv; figure 7b_assumptions.png.
Diagnostics use imputed set 1 and the Full set; odds ratios and likelihood-ratio tests use all 5 sets.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix
from scipy import stats
from sklearn.linear_model import LogisticRegression

from step6_tools import TABLES
from step7_tools import FIGS7, SETS, cal_slope, firth, load, make_design, outer_folds

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
sets5 = load("train")
d1 = sets5[1]
y = d1.y.to_numpy()
x1, _ = make_design(d1, d1, SETS["Full"])
n = len(y)

# ---------- separation ----------
rows = []
for c in x1.columns:
    on = x1[c] == 1 if c != "vehicle_age" else x1[c] >= 0
    rows.append({"column": c, "records with level": int(on.sum()), "injured among them": int(y[on.to_numpy()].sum()),
                 "injured outside": int(y[~on.to_numpy()].sum()) if c != "vehicle_age" else np.nan})
sep = pd.DataFrame(rows)
flag = []
for m, d in sets5.items():
    xm, _ = make_design(d, d, SETS["Full"])
    r = sm.Logit(d.y.to_numpy(), sm.add_constant(xm)).fit(disp=0, maxiter=200)
    flag.append(r.params.abs().drop("const").gt(8))
sep["plain fit diverges (|coef| > 8) in n of 5 sets"] = pd.concat(flag, axis=1).sum(1).reindex(sep.column).to_numpy()
sep.to_csv(TABLES / "7b_separation.csv", index=False)

# ---------- Firth fits pooled over 5 sets: odds ratios and penalised likelihood-ratio tests ----------
def firth_pooled(cols):
    est, var = [], []
    for m, d in sets5.items():
        x, _ = make_design(d, d, cols)
        b, cov, _, _ = firth(x, d.y.to_numpy())
        est.append(pd.Series(b, index=["const"] + list(x.columns))); var.append(pd.Series(np.diag(cov), index=est[-1].index))
    est, var = pd.concat(est, axis=1), pd.concat(var, axis=1)
    q, w, b = est.mean(1), var.mean(1), est.var(1, ddof=1)
    t = w + 1.2 * b
    df = 4 * (1 + w / (1.2 * b)) ** 2
    se, crit = np.sqrt(t), stats.t.ppf(0.975, df)
    return pd.DataFrame({"OR": np.exp(q), "low": np.exp(q - crit * se), "high": np.exp(q + crit * se), "p": 2 * stats.t.sf(abs(q / se), df)}).drop("const")


rows = []
for name in ["Full", "No exploratory", "BIC"]:
    p = firth_pooled(SETS[name]); p.insert(0, "set", name); rows.append(p)
orr = pd.concat(rows)
orr.round(3).to_csv(TABLES / "7b_odds_ratios_firth.csv")


def plr(cols):
    out = []
    for m, d in sets5.items():
        x, _ = make_design(d, d, cols)
        out.append(firth(x, d.y.to_numpy())[2])
    return np.array(out)


full_l = plr(SETS["Full"])
rows = []
for a_, b_ in [("BIC", "No exploratory"), ("No exploratory", "Full"), ("BIC", "Full")]:
    la, lb = plr(SETS[a_]), plr(SETS[b_])
    k = make_design(d1, d1, SETS[b_])[0].shape[1] - make_design(d1, d1, SETS[a_])[0].shape[1]
    s = 2 * (lb - la)
    rows.append({"test": f"{a_} -> {b_}", "extra columns": k, "mean penalised LR chi-square": s.mean(), "median p": np.median(stats.chi2.sf(s, k)), "largest p": stats.chi2.sf(s, k).max()})
for drop in ["ads_2plus", "night", "road_group", "vehicle_age"]:
    cols = [c for c in SETS["Full"] if c != drop]
    k = x1.shape[1] - make_design(d1, d1, cols)[0].shape[1]
    s = 2 * (full_l - plr(cols))
    rows.append({"test": f"Full without {drop}", "extra columns": k, "mean penalised LR chi-square": s.mean(), "median p": np.median(stats.chi2.sf(s, k)), "largest p": stats.chi2.sf(s, k).max()})
pd.DataFrame(rows).round(4).to_csv(TABLES / "7b_lr_firth.csv", index=False)

# ---------- linearity of the log-odds in vehicle age ----------
age = d1.vehicle_age.to_numpy()
xb, cov0, l_lin, p_lin = firth(x1, y)
bt = np.column_stack([x1.to_numpy(), (age + 1) * np.log(age + 1)])
b_bt, cov_bt, l_bt, _ = firth(bt, y)
bt_z, bt_p = b_bt[-1] / np.sqrt(cov_bt[-1, -1]), 2 * stats.norm.sf(abs(b_bt[-1] / np.sqrt(cov_bt[-1, -1])))
spl = np.asarray(dmatrix("cr(a, df=4) - 1", {"a": age}))
bands = pd.cut(age, [-1, 0, 1, 2, 4, 100], labels=["0", "1", "2", "3-4", "5+"])


def plain_ll(x, yy):
    """Ordinary log-likelihood (Firth's penalised value cannot be compared across different designs)."""
    return sm.Logit(yy, sm.add_constant(np.asarray(x, float))).fit(disp=0, maxiter=200).llf


# likelihood-ratio tests of the age shape, in each imputed set (ordinary likelihood); median p reported
lr_sp, lr_bd, k_sp, k_bd = [], [], 0, 0
for m, d in sets5.items():
    xm, _ = make_design(d, d, SETS["Full"])
    ym, am = d.y.to_numpy(), d.vehicle_age.to_numpy()
    rest = xm.drop(columns="vehicle_age").to_numpy()
    base = plain_ll(xm, ym)
    x_sp = np.column_stack([rest, np.asarray(dmatrix("cr(a, df=4) - 1", {"a": am}))])
    bm = pd.cut(am, [-1, 0, 1, 2, 4, 100], labels=["0", "1", "2", "3-4", "5+"])
    x_bd = np.column_stack([rest, pd.get_dummies(bm, drop_first=True).to_numpy(float)])
    lr_sp.append(2 * (plain_ll(x_sp, ym) - base)); lr_bd.append(2 * (plain_ll(x_bd, ym) - base))
    k_sp, k_bd = x_sp.shape[1] - xm.shape[1], x_bd.shape[1] - xm.shape[1]
lin = pd.DataFrame([
    {"check": "Box-Tidwell (age + 1) x ln(age + 1) term, set 1 (Firth)", "statistic": bt_z, "df": 1, "p": bt_p},
    {"check": "natural cubic spline (4 df) against linear age, median of 5 sets", "statistic": np.median(lr_sp), "df": k_sp, "p": np.median(stats.chi2.sf(lr_sp, k_sp))},
    {"check": "5 age bands against linear age, median of 5 sets", "statistic": np.median(lr_bd), "df": k_bd, "p": np.median(stats.chi2.sf(lr_bd, k_bd))}])
lin.round(4).to_csv(TABLES / "7b_linearity.csv", index=False)

# ---------- influence: Cook's distance and exact leave-one-out DFBETAS (Firth) ----------
xx = np.column_stack([np.ones(n), x1.to_numpy()])
w = p_lin * (1 - p_lin)
hat = np.einsum("ij,jk,ik->i", xx * np.sqrt(w)[:, None], cov0, xx * np.sqrt(w)[:, None])
cook = (y - p_lin) ** 2 / w * hat / (1 - hat) ** 2 / xx.shape[1]
dfb = np.zeros((n, xx.shape[1]))
for i in range(n):
    keep = np.arange(n) != i
    b_i, cov_i, _, _ = firth(x1.to_numpy()[keep], y[keep])
    dfb[i] = (xb - b_i) / np.sqrt(np.diag(cov0))
cut = 2 / np.sqrt(n)
inf = pd.DataFrame({"column": ["const"] + list(x1.columns), "max |DFBETAS|": np.abs(dfb).max(0), f"records above 2/sqrt(n) = {cut:.3f}": (np.abs(dfb) > cut).sum(0)})
big = np.abs(dfb).max(1) > 0.5  # records that move any coefficient by more than half a standard error
b_wo, _, _, _ = firth(x1.to_numpy()[~big], y[~big])
inf["OR with all records"] = np.exp(xb); inf["OR without influential records"] = np.exp(b_wo)
inf.round(3).to_csv(TABLES / "7b_influence.csv", index=False)
pd.DataFrame([{"largest Cook's distance": cook.max(), "records above 4/n": int((cook > 4 / n).sum()), "4/n": 4 / n, "largest |DFBETAS|": np.abs(dfb).max(),
               "records with |DFBETAS| above 0.5": int(big.sum()), "injured among them": int(y[big].sum())}]).round(4).to_csv(TABLES / "7b_influence_summary.csv", index=False)

# ---------- fit: Hosmer-Lemeshow, Stukel ----------
g = pd.qcut(p_lin, 10, duplicates="drop")
ob = pd.Series(y).groupby(g.codes).sum(); ex = pd.Series(p_lin).groupby(g.codes).sum(); nn = pd.Series(p_lin).groupby(g.codes).size()
hl = (((ob - ex) ** 2) / (ex * (1 - ex / nn))).sum(); hl_df = len(ob) - 2
eta = xx @ xb
x_st = np.column_stack([x1.to_numpy(), np.where(eta > 0, eta ** 2, 0), np.where(eta <= 0, -eta ** 2, 0)])
st = 2 * (plain_ll(x_st, y) - plain_ll(x1, y))  # ordinary likelihood, score terms from the Firth fit
fit = pd.DataFrame([{"test": f"Hosmer-Lemeshow ({len(ob)} groups)", "statistic": hl, "df": hl_df, "p": stats.chi2.sf(hl, hl_df)},
                    {"test": "Stukel (two extra terms)", "statistic": st, "df": 2, "p": stats.chi2.sf(st, 2)}])
fit.round(4).to_csv(TABLES / "7b_fit.csv", index=False)

# ---------- figure: empirical logit by age band and calibration of out-of-fold risks ----------
folds = outer_folds(y)
oof = np.zeros((len(sets5), n))
for m, d in sets5.items():
    for a, b in folds[:5]:
        xa, xb_ = make_design(d.iloc[a], d.iloc[b], SETS["Full"])
        oof[m - 1, b] = LogisticRegression(penalty=None, max_iter=2000).fit(xa, d.y.to_numpy()[a]).predict_proba(xb_)[:, 1]
risk = oof.mean(0)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
tb = pd.DataFrame({"band": bands, "y": y, "age": age}).groupby("band")
cnt, inj, mean_age = tb.y.size(), tb.y.sum(), tb.age.mean()
el = np.log((inj + 0.5) / (cnt - inj + 0.5)); se = np.sqrt(1 / (inj + 0.5) + 1 / (cnt - inj + 0.5))
ax[0].errorbar(mean_age, el, yerr=1.96 * se, fmt="o", color=ORANGE, capsize=3, label="empirical logit, 95% interval")
grid = np.linspace(0, age.max(), 50)
xs = np.column_stack([np.ones(n), age])
b_age = firth(age.reshape(-1, 1), y)[0]
ax[0].plot(grid, b_age[0] + b_age[1] * grid, color="k", lw=1.2, label="straight line (vehicle age alone)")
for k, (a_, e_, c_) in enumerate(zip(mean_age, el, cnt)):
    ax[0].annotate(f"n={c_}", (a_, e_), textcoords="offset points", xytext=(6, -12), fontsize=8)
ax[0].set(xlabel="vehicle age (years)", ylabel="log-odds of injury", title="Vehicle age: log-odds against age band"); ax[0].legend(frameon=False, fontsize=8)
q = pd.qcut(risk, 5, duplicates="drop")
cal = pd.DataFrame({"risk": risk, "y": y, "q": q.codes}).groupby("q").agg(p=("risk", "mean"), obs=("y", "mean"), k=("y", "sum"), n=("y", "size"))
lo = np.array([stats.beta.ppf(0.025, k, nn_ - k + 1) if k > 0 else 0 for k, nn_ in zip(cal.k, cal.n)]); hi = np.array([stats.beta.ppf(0.975, k + 1, nn_ - k) for k, nn_ in zip(cal.k, cal.n)])
ax[1].errorbar(cal.p, cal.obs, yerr=[cal.obs - lo, hi - cal.obs], fmt="o", color=ORANGE, capsize=3)
ax[1].plot([0, 0.5], [0, 0.5], color="k", lw=0.8, ls=":"); ax[1].text(0.3, 0.27, "perfect calibration", fontsize=8, rotation=35)
ax[1].set(xlabel="predicted risk (out of fold)", ylabel="observed share injured", title=f"Calibration of the Full model, slope {cal_slope(y, risk):.2f}", xlim=(0, 0.55), ylim=(0, 0.55))
fig.tight_layout(); fig.savefig(FIGS7 / "7b_assumptions.png", dpi=150)
for nme in ["sep", "lin", "fit"]:
    print(eval(nme).round(3).to_string())
print(pd.read_csv(TABLES / "7b_influence_summary.csv").to_string()); print(inf.round(2).to_string()); print(pd.read_csv(TABLES / "7b_lr_firth.csv").to_string()); print(orr.round(2).to_string()); print(cal.round(3))
