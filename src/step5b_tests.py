"""Step 5b: the confirmatory tests, run on each of the 20 MICE sets and pooled.

Pooling: Rubin's rules (estimates), D2 rule (chi-square / F statistics), median p (exact and permutation tests).
Cross-checks: bootstrap intervals, permutation p-values, log scale. Holm over the 15 main tests.
Tables reports/tables/5b_*.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
rng = np.random.default_rng(411)
N_PERM, N_BOOT = 5000, 1000

mice = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
mice = mice[~mice.injury_imputed]  # multiple imputation, then deletion of the 28 unknown injuries


def prepare(d):
    d = d.copy()
    d["y"] = (d.injury == "yes").astype(int)
    d["road4"] = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]), "other")
    d["night"] = d.hour.isin([21, 22, 23, 0, 1, 2]).astype(int)
    d["ads2"] = (d.n_sv_contact >= 2).astype(int)
    d["cp2"] = (d.n_cp_contact >= 2).astype(int)
    d["cp3"] = d.n_cp_contact.clip(upper=2).astype(int)
    d["ads3"] = d.n_sv_contact.clip(upper=2).astype(int)
    d["company2"] = np.where(d.reporting_entity == "waymo llc", "waymo", "other")
    d["partner2"] = np.where(d.crash_with == "light vehicle", "light vehicle", "other")
    d["age1"] = np.log1p((2026 - d.model_year).clip(lower=0))  # model year 2027 -> age 0
    d["logspeed"] = np.log1p(d.speed_mph)
    d["moving"] = d.speed_mph.where(d.speed_mph > 0)
    return d


sets = [prepare(g) for _, g in mice.groupby("imp")]
M = len(sets)


# ---------- pooling ----------
def rubin(est, var):
    est, var = np.asarray(est, float), np.asarray(var, float)
    q, u, b = est.mean(), var.mean(), est.var(ddof=1)
    t = u + (1 + 1 / M) * b
    r = (1 + 1 / M) * b / u
    df = (M - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    se = np.sqrt(t)
    p = 2 * stats.t.sf(abs(q) / se, df)
    return q, se, df, p, r / (1 + r)  # last: share of variance due to imputation


def d2(stat, k):
    d = np.asarray(stat, float)
    sq = np.sqrt(d)
    r2 = (1 + 1 / M) * sq.var(ddof=1)
    val = max((d.mean() / k - (M + 1) / (M - 1) * r2) / (1 + r2), 0)
    v = k ** (-3 / M) * (M - 1) * (1 + 1 / r2) ** 2 if r2 > 0 else 1e6
    return val, stats.f.sf(val, k, v)


# ---------- count tests ----------
def table(d, x, ref=None):
    return pd.crosstab(d[x], d.y).reindex(columns=[0, 1], fill_value=0)


def or_from(t2):
    """OR of row 1 against row 0 (injury yes), Haldane when a cell is empty."""
    a = t2.values.astype(float)
    if (a == 0).any():
        a = a + 0.5
    lo = np.log(a[1, 1] * a[0, 0] / (a[1, 0] * a[0, 1]))
    return lo, (1 / a).sum()


def count_test(d, x, exposed=None, ref=None, force_fisher=False):
    """chi-square (or Fisher / Monte Carlo) per set; returns per-set dict."""
    t = table(d, x)
    if exposed is not None:  # 2 x 2: exposed vs ref
        t = t.loc[[ref, exposed]]
    tv = t.values
    chi2, p, dof, exp = stats.chi2_contingency(tv, correction=False)
    n = tv.sum()
    two = tv.shape == (2, 2)
    ok = exp.min() >= 5 if two else (exp.min() >= 1 and (exp < 5).mean() <= 0.2)
    out = {"chi2": chi2, "dof": dof, "p_chi": p, "ok": ok, "n": n,
           "V": np.sqrt(chi2 / (n * min(tv.shape[0] - 1, 1))), "table": tv}
    if two:
        out["fisher_p"] = stats.fisher_exact(tv)[1]
        out["logOR"], out["var"] = or_from(pd.DataFrame(tv))
    elif not ok:  # Monte Carlo chi-square: simulated tables with the same margins
        out["mc_p"] = mc_chi2(tv, chi2)
    return out


def mc_chi2(tv, chi2_obs, sims=10000):
    rows, cols = np.repeat(np.arange(tv.shape[0]), tv.sum(axis=1)), np.repeat(np.arange(tv.shape[1]), tv.sum(axis=0))
    exp = np.outer(tv.sum(1), tv.sum(0)) / tv.sum()
    hit = 0
    for _ in range(sims):
        s = pd.crosstab(rows, rng.permutation(cols)).reindex(index=range(tv.shape[0]), columns=range(tv.shape[1]), fill_value=0).values
        hit += ((s - exp) ** 2 / exp).sum() >= chi2_obs - 1e-9
    return (hit + 1) / (sims + 1)


def pool_count(name, runs, family=True):
    two = "fisher_p" in runs[0]
    ok_share = np.mean([r["ok"] for r in runs])
    if two and ok_share < 0.5:
        test, p = "Fisher's exact (median p)", float(np.median([r["fisher_p"] for r in runs]))
    elif (not two) and ok_share < 0.5:
        test, p = "Monte Carlo chi-square (median p)", float(np.median([r["mc_p"] for r in runs]))
    else:
        val, p = d2([r["chi2"] for r in runs], runs[0]["dof"])
        test = f"chi-square, df {runs[0]['dof']} (D2)"
    row = {"test": name, "method": test, "p": p, "n": int(np.mean([r["n"] for r in runs])),
           "chi2 (mean)": np.mean([r["chi2"] for r in runs]),
           "Cramer V / phi (mean)": np.mean([np.sqrt(r["chi2"] / r["n"] / (1 if two else min(r["table"].shape[0] - 1, 1))) for r in runs]),
           "expected-count rule met in sets": f"{int(ok_share * M)}/{M}", "main": family}
    if two:
        q, se, df, _, fmi = rubin([r["logOR"] for r in runs], [r["var"] for r in runs])
        tcrit = stats.t.ppf(0.975, df)
        row.update({"OR": np.exp(q), "OR low": np.exp(q - tcrit * se), "OR high": np.exp(q + tcrit * se), "fraction missing info": fmi})
    return row


def adj_residuals(d, col, levels):
    out = []
    for dd in d:
        t = table(dd, col).loc[levels].values.astype(float)
        n, rs, cs = t.sum(), t.sum(1, keepdims=True), t.sum(0, keepdims=True)
        e = rs * cs / n
        out.append(((t - e) / np.sqrt(e * (1 - rs / n) * (1 - cs / n)))[:, 1])
    return np.mean(out, axis=0)


def trend(d, x):
    t = table(d, x).values.astype(float)
    w = np.arange(t.shape[0], dtype=float)
    nt, y1 = t.sum(1), t[:, 1]
    N, pbar = nt.sum(), y1.sum() / nt.sum()
    z = (w @ (y1 - nt * pbar)) / np.sqrt(pbar * (1 - pbar) * (nt @ w ** 2 - (nt @ w) ** 2 / N))
    C = sum(t[i, 0] * t[j, 1] for i in range(len(w)) for j in range(i + 1, len(w)))
    D = sum(t[i, 1] * t[j, 0] for i in range(len(w)) for j in range(i + 1, len(w)))
    gamma = (C - D) / (C + D)
    somers = stats.somersd(d[x], d.y).statistic
    return z ** 2, gamma, somers, np.sign(z)


count_rows, resid_rows = [], []


def run_count(name, fn, main=True):
    runs = [fn(d) for d in sets]
    count_rows.append(pool_count(name, runs, main))


run_count("Q1 omnibus: crash partner (5) x injury", lambda d: count_test(d, "crash_with"))
for lv in ["heavy vehicle", "fixed object/animal", "vulnerable road user", "other/unknown"]:
    run_count(f"Q1 follow-up: {lv} vs light vehicle",
              lambda d, lv=lv: count_test(d[d.crash_with.isin([lv, "light vehicle"])], "crash_with", lv, "light vehicle"))
run_count("Q2a: ADS contact 2+ vs 0-1", lambda d: count_test(d, "ads2", 1, 0))
run_count("Q2b: partner contact 2+ vs 0-1", lambda d: count_test(d, "cp2", 1, 0))
# ADS trend dropped: no 0 level, so it repeats Q2a (student, 6 Dec)
for nm, col in [("Q2c: trend partner contact (0, 1, 2+)", "cp3")]:
    tr = [trend(d, col) for d in sets]
    val, p = d2([t[0] for t in tr], 1)
    count_rows.append({"test": nm, "method": "Cochran-Armitage trend (D2)", "p": p, "n": len(sets[0]), "chi2 (mean)": np.mean([t[0] for t in tr]),
                       "gamma": np.mean([t[1] for t in tr]), "Somers d": np.mean([t[2] for t in tr]), "main": True})
run_count("Q3a: road group (4) x injury", lambda d: count_test(d, "road4"))
park = lambda d: d.assign(park=(d.road4 == "parking lot").astype(int))
run_count("Q3b: parking lot vs other roads", lambda d: count_test(park(d), "park", 1, 0))
run_count("Q3c: night (21-2 h) vs day", lambda d: count_test(d, "night", 1, 0))
# not in the family: Q2b by partner, within-stratum checks
for lv in ["light vehicle", "other"]:
    run_count(f"check: Q2b partner contact 2+ within partner = {lv}", lambda d, lv=lv: count_test(d[d.partner2 == lv], "cp2", 1, 0), main=False)
for lv in ["waymo", "other"]:
    run_count(f"check: Q3c night within company = {lv}", lambda d, lv=lv: count_test(d[d.company2 == lv], "night", 1, 0), main=False)
count = pd.DataFrame(count_rows)

ar = adj_residuals(sets, "crash_with", ["fixed object/animal", "heavy vehicle", "light vehicle", "other/unknown", "vulnerable road user"])
resid = pd.DataFrame({"crash partner": ["fixed object/animal", "heavy vehicle", "light vehicle", "other/unknown", "vulnerable road user"],
                      "adjusted residual (injured, mean of sets)": ar, "beyond Bonferroni cut-off 2.58": np.abs(ar) > 2.58})


# ---------- numeric tests ----------
def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    t = (a.mean() - b.mean()) / np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    g = (a.mean() - b.mean()) / sp * (1 - 3 / (4 * (len(a) + len(b)) - 9))
    return a.mean() - b.mean(), np.sqrt(va + vb), t, df, g


def perm_p(x, lab, sims=N_PERM):
    """Permutation p of the Welch t: injury labels shuffled."""
    x = np.asarray(x, float)
    obs = abs(welch(x[lab == 1], x[lab == 0])[2])
    n1, n = lab.sum(), len(x)
    P = np.argsort(rng.random((sims, n)), axis=1)[:, :n1]  # random n1 positions per shuffle = injured group
    L = np.zeros((sims, n)); np.put_along_axis(L, P, 1.0, axis=1)
    s1, s2 = L @ x, L @ x ** 2
    m1 = s1 / n1; v1 = (s2 - n1 * m1 ** 2) / (n1 - 1)
    n0 = n - n1; m0 = (x.sum() - s1) / n0; v0 = (x @ x - s2 - n0 * m0 ** 2) / (n0 - 1)
    t = (m1 - m0) / np.sqrt(v1 / n1 + v0 / n0)
    return ((np.abs(t) >= obs - 1e-12).sum() + 1) / (sims + 1)


def two_group(name, var, d_list=None, scale="raw", col_override=None, boot=True, perm=True):
    runs, boots, pperm = [], [], []
    for d in (d_list or sets):
        x = d[var]
        a, b = x[d.y == 1].values, x[d.y == 0].values
        diff, se, t, df, g = welch(a, b)
        runs.append((diff, se ** 2, df, g))
        if boot:
            boots.append(rng.choice(a, (N_BOOT, len(a))).mean(1) - rng.choice(b, (N_BOOT, len(b))).mean(1))
        if perm:
            pperm.append(perm_p(x.values, d.y.values))
    q, se, df, p, fmi = rubin([r[0] for r in runs], [r[1] for r in runs])
    tc = stats.t.ppf(0.975, df)
    row = {"test": name, "scale": scale, "difference (injured - not)": q, "95% CI low": q - tc * se, "95% CI high": q + tc * se,
           "Welch t p (Rubin)": p, "Hedges g (mean)": np.mean([r[3] for r in runs]), "fraction missing info": fmi}
    if boot:
        bb = np.concatenate(boots)
        row.update({"bootstrap CI low": np.percentile(bb, 2.5), "bootstrap CI high": np.percentile(bb, 97.5)})
    if perm:
        row["permutation p (median)"] = float(np.median(pperm))
    return row


num_rows = [two_group("Q4 model year", "model_year"),
            two_group("Q4 vehicle age log(age + 1)", "age1", scale="log (sensitivity)", boot=False, perm=False),
            two_group("Q5a speed (mph)", "speed_mph"),
            two_group("Q5a speed log(speed + 1)", "logspeed", scale="log (sensitivity)", boot=False, perm=False)]
for co in ["waymo", "other"]:
    num_rows.append(two_group(f"check: Q4 model year within company = {co}", "model_year", [d[d.company2 == co] for d in sets],
                              scale="stratum", boot=False, perm=False))
# blocked check: company as block (HC3)
est, var, ints = [], [], []
for d in sets:
    f = smf.ols("model_year ~ y + C(company2)", d).fit(cov_type="HC3")
    est.append(f.params["y"]); var.append(f.bse["y"] ** 2)
q, se, df, p, fmi = rubin(est, var)
num_rows.append({"test": "check: Q4 model year blocked by company (OLS, HC3)", "scale": "block", "difference (injured - not)": q,
                 "95% CI low": q - stats.t.ppf(0.975, df) * se, "95% CI high": q + stats.t.ppf(0.975, df) * se,
                 "Welch t p (Rubin)": p, "fraction missing info": fmi})
num = pd.DataFrame(num_rows)


# ---------- Q5b: Welch ANOVA of moving speed by road ----------
ROADS = ["intersection", "other", "parking lot", "street"]


def welch_F(x, lab, k=4):
    n = np.bincount(lab, minlength=k).astype(float)
    m = np.bincount(lab, x, k) / n
    v = (np.bincount(lab, x ** 2, k) - n * m ** 2) / (n - 1)
    w = n / v
    mw = (w * m).sum() / w.sum()
    A = (w * (m - mw) ** 2).sum() / (k - 1)
    Bc = 1 + 2 * (k - 2) / (k ** 2 - 1) * ((1 - w / w.sum()) ** 2 / (n - 1)).sum()
    return A / Bc


anova_rows, perm_ps, pair_runs = [], [], {}
for d in sets:
    s = d.dropna(subset=["moving"])
    groups = [s.moving[s.road4 == r].values for r in ROADS]
    w = anova_oneway(groups, use_var="unequal", welch_correction=True)
    f = anova_oneway(groups, use_var="equal")
    allx = np.concatenate(groups); gm = allx.mean()
    ssb = sum(len(g) * (g.mean() - gm) ** 2 for g in groups); sst = ((allx - gm) ** 2).sum()
    msw = (sst - ssb) / (len(allx) - 4)
    anova_rows.append({"welch_stat": w.statistic * 3, "welch_F": w.statistic, "df2": w.df_denom, "f_stat": f.statistic * 3,
                       "eta2": ssb / sst, "omega2": (ssb - 3 * msw) / (sst + msw), "n": len(allx)})
    x = s.moving.values; lab = pd.Categorical(s.road4, ROADS).codes
    obs = welch_F(x, lab)
    perm_ps.append(((np.array([welch_F(x, rng.permutation(lab)) for _ in range(N_PERM)]) >= obs).sum() + 1) / (N_PERM + 1))
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = groups[i], groups[j]
            va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
            df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
            pair_runs.setdefault((ROADS[i], ROADS[j]), []).append((a.mean() - b.mean(), va + vb, df))
aw = pd.DataFrame(anova_rows)
val_w, p_w = d2(aw.welch_stat, 3)
val_f, p_f = d2(aw.f_stat, 3)
anova = pd.DataFrame([{"test": "Q5b Welch ANOVA, moving speed by road (4 groups)", "method": "Welch F x 3 pooled by D2", "F (D2)": val_w,
                       "p": p_w, "n": int(aw.n.mean()), "eta2 (mean)": aw.eta2.mean(), "omega2 (mean)": aw.omega2.mean(),
                       "permutation p (median)": float(np.median(perm_ps)), "ordinary F p (D2), shown for comparison": p_f}])
pairs = []
for (a, b), r in pair_runs.items():
    q, se, df, _, _ = rubin([x[0] for x in r], [x[1] for x in r])
    dfw = np.mean([x[2] for x in r])
    pairs.append({"pair": f"{a} - {b}", "difference (mph)": q, "95% CI low": q - stats.studentized_range.ppf(0.95, 4, dfw) / np.sqrt(2) * se,
                  "95% CI high": q + stats.studentized_range.ppf(0.95, 4, dfw) / np.sqrt(2) * se,
                  "Games-Howell p": stats.studentized_range.sf(abs(q) / se * np.sqrt(2), 4, dfw)})
pairs = pd.DataFrame(pairs)
# blocked check: moving ~ injury + road (HC3)
est, var, pint = [], [], []
for d in sets:
    s = d.dropna(subset=["moving"])
    f = smf.ols("moving ~ y + C(road4)", s).fit(cov_type="HC3")
    est.append(f.params["y"]); var.append(f.bse["y"] ** 2)
    g = smf.ols("moving ~ y * C(road4)", s).fit(cov_type="HC3")
    pint.append(g.wald_test(" , ".join(k + " = 0" for k in g.params.index if ":" in k), scalar=True).pvalue)
q, se, df, p, _ = rubin(est, var)
blocked = pd.DataFrame([{"test": "check: moving speed ~ injury + road (HC3)", "injury effect (mph)": q, "p": p,
                         "injury x road interaction p (median)": float(np.median(pint))}])

# ---------- Holm over the 15 main tests ----------
main = count[count.main].copy()
mrows = [{"test": r.test, "p": r.p} for r in main.itertuples()]
mrows += [{"test": "Q4 model year, Welch t", "p": num.iloc[0]["Welch t p (Rubin)"]},
          {"test": "Q5a speed, Welch t", "p": num.iloc[2]["Welch t p (Rubin)"]},
          {"test": "Q5b moving speed by road, Welch ANOVA", "p": p_w}]
holm = pd.DataFrame(mrows)
holm["Holm p"] = multipletests(holm.p, method="holm")[1]
holm["significant (Holm < 0.05)"] = holm["Holm p"] < 0.05
assert len(holm) == 14, len(holm)

for name, df_ in [("count_tests", count), ("adjusted_residuals", resid), ("numeric_tests", num), ("anova", anova),
                  ("games_howell", pairs), ("anova_blocked", blocked), ("holm", holm)]:
    df_.to_csv(TABLES / f"5b_{name}.csv", index=False, float_format="%.5g")

pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60)
for df_ in [count, resid, num, anova, pairs, blocked, holm]:
    print(df_.round(4).to_string(index=False)); print()
