"""Step 5c (part 1): Simpson's paradox, confounding and interaction checks with the Cochran-Mantel-Haenszel test,
and company-clustered standard errors. 20 MICE sets pooled (Rubin, D2, median p).
Tables reports/tables/5c_*.csv.
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
rng = np.random.default_rng(411)

mice = pd.read_csv(DATA / "mice_mar_current.csv", keep_default_na=False, na_values=[""])
mice = mice[~mice.injury_imputed]


def prepare(d):
    d = d.copy()
    d["y"] = (d.injury == "yes").astype(int)
    d["road4"] = d.roadway_type.where(d.roadway_type.isin(["street", "intersection", "parking lot"]), "other")
    d["night"] = d.hour.isin([21, 22, 23, 0, 1, 2]).astype(int)
    d["ads2"] = (d.n_sv_contact >= 2).astype(int)
    d["cp2"] = (d.n_cp_contact >= 2).astype(int)
    d["company2"] = np.where(d.reporting_entity == "waymo llc", "waymo", "other")
    d["company3"] = np.where(d.reporting_entity == "waymo llc", "waymo", np.where(d.reporting_entity == "zoox, inc.", "zoox", "other"))
    d["partner2"] = np.where(d.crash_with == "light vehicle", "light vehicle", "other")
    d["vru"] = (d.crash_with == "vulnerable road user").astype(int)
    d["park"] = (d.road4 == "parking lot").astype(int)
    d["operator"] = (d.operator_present == "yes").astype(int)
    d["old"] = (d.model_year <= 2023).astype(int)
    d["year"] = d.inc_year.astype(str)
    return d


sets = [prepare(g) for _, g in mice.groupby("imp")]
M = len(sets)


def rubin(est, var):
    est, var = np.asarray(est, float), np.asarray(var, float)
    q, u, b = est.mean(), var.mean(), est.var(ddof=1)
    r = (1 + 1 / M) * b / u
    return q, np.sqrt(u + (1 + 1 / M) * b), ((M - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6)


def d2(stat, k):
    d = np.asarray(stat, float)
    r2 = (1 + 1 / M) * np.sqrt(d).var(ddof=1)
    val = max((d.mean() / k - (M + 1) / (M - 1) * r2) / (1 + r2), 0)
    v = k ** (-3 / M) * (M - 1) * (1 + 1 / r2) ** 2 if r2 > 0 else 1e6
    return stats.f.sf(val, k, v)


def tab(d, x):
    """2 x 2 [[unexposed no, unexposed yes], [exposed no, exposed yes]] + 0.5 when a cell is empty."""
    t = pd.crosstab(d[x], d.y).reindex(index=[0, 1], columns=[0, 1], fill_value=0).values.astype(float)
    return t + 0.5 if (t == 0).any() else t


def lor(t):
    return np.log(t[1, 1] * t[0, 0] / (t[1, 0] * t[0, 1])), (1 / t).sum()


def gail_simon(z, sims=20000):
    """Qualitative interaction (direction change): min(sum of positive z^2, sum of negative z^2); null at all effects 0."""
    z = np.asarray(z)
    obs = min((z[z > 0] ** 2).sum(), (z[z < 0] ** 2).sum())
    zz = rng.standard_normal((sims, len(z)))
    sim = np.minimum((np.where(zz > 0, zz, 0) ** 2).sum(1), (np.where(zz < 0, zz, 0) ** 2).sum(1))
    return (sim >= obs).mean()


CHECKS = [("Q1 vulnerable road user vs light vehicle", "vru", ["company2", "year"], lambda d: d[d.crash_with.isin(["vulnerable road user", "light vehicle"])]),
          ("Q3 parking lot vs other roads", "park", ["company2", "partner2"], lambda d: d),
          ("Q2 ADS contact 2+", "ads2", ["company2", "partner2"], lambda d: d),
          ("Q2 partner contact 2+", "cp2", ["company2", "partner2"], lambda d: d),
          ("Q3 night (21-2 h)", "night", ["company2", "partner2"], lambda d: d),
          ("operator present", "operator", ["company2", "partner2"], lambda d: d)]

cmh_rows, strata_rows = [], []
for name, x, strat_vars, sub in CHECKS:
    for sv in strat_vars:
        crude, mh, cmh_chi, bd_chi, gs_p, strat = [], [], [], [], [], {}
        levels = None
        for d in sets:
            s = sub(d)
            lv = sorted(s[sv].unique())
            tabs = [tab(s[s[sv] == l], x) for l in lv]
            keep = [t for t in tabs if t.sum(1).min() > 0 and t.sum(0).min() > 0]
            st = StratifiedTable(keep)
            crude.append(lor(tab(s, x)))
            mh.append((np.log(st.oddsratio_pooled), st.logodds_pooled_se ** 2))
            cmh_chi.append(st.test_null_odds(correction=False).statistic)
            bd = st.test_equal_odds(adjust=False)
            bd_chi.append((bd.statistic, len(keep) - 1))
            zs = [lor(t)[0] / np.sqrt(lor(t)[1]) for t in tabs]
            gs_p.append(gail_simon(zs, 4000))
            for l, t in zip(lv, tabs):
                strat.setdefault(l, []).append((*lor(t), s[s[sv] == l][x].sum(), int(t[:, 1].sum()), int(t.sum())))
            levels = lv
        qc, sc, dfc = rubin([c[0] for c in crude], [c[1] for c in crude])
        qm, sm_, dfm = rubin([c[0] for c in mh], [c[1] for c in mh])
        tc, tm = stats.t.ppf(0.975, dfc), stats.t.ppf(0.975, dfm)
        k = bd_chi[0][1]
        p_bd = d2([b[0] for b in bd_chi], k) if k >= 1 else np.nan
        row = {"question": name, "stratified by": sv, "crude OR": np.exp(qc), "crude low": np.exp(qc - tc * sc), "crude high": np.exp(qc + tc * sc),
               "MH OR": np.exp(qm), "MH low": np.exp(qm - tm * sm_), "MH high": np.exp(qm + tm * sm_),
               "CMH p (D2)": d2(cmh_chi, 1), "Breslow-Day p (D2)": p_bd, "Gail-Simon p (median)": float(np.median(gs_p)),
               "MH vs crude, % apart": 100 * (np.exp(qm) / np.exp(qc) - 1)}
        small = []
        for l in levels:
            q, s_, _ = rubin([r[0] for r in strat[l]], [r[1] for r in strat[l]])
            inj = int(np.mean([r[3] for r in strat[l]]))
            exposed = int(np.mean([r[2] for r in strat[l]]))
            strata_rows.append({"question": name, "stratified by": sv, "stratum": l, "records": int(np.mean([r[4] for r in strat[l]])),
                                "exposed": exposed, "injuries": inj, "OR": np.exp(q), "low": np.exp(q - 1.96 * s_), "high": np.exp(q + 1.96 * s_)})
            if inj < 5:
                small.append(l)
        reading = []
        if abs(row["MH vs crude, % apart"]) > 10:
            reading.append("confounding (MH and crude OR more than 10% apart)")
        if p_bd < 0.05:
            reading.append("interaction (Breslow-Day p < 0.05)")
        if row["Gail-Simon p (median)"] < 0.05:
            reading.append("direction changes (Gail-Simon)")
        if small:
            reading.append(f"strata with fewer than 5 injuries: {', '.join(small)}")
        row["reading"] = "; ".join(reading) or "no confounding, no interaction"
        cmh_rows.append(row)
cmh = pd.DataFrame(cmh_rows)
strata = pd.DataFrame(strata_rows)

# ---------- clustered standard errors ----------
FORM = ("y ~ C(crash_with, Treatment('light vehicle')) + C(road4, Treatment('street')) + operator + C(company3, Treatment('waymo'))"
        " + old + night + ads2 + cp2")
ordn, clus, names = [], [], None
for d in sets:
    d = d.reset_index(drop=True)
    f0 = smf.logit(FORM, d).fit(disp=0)
    f1 = smf.logit(FORM, d).fit(disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(d.reporting_entity)[0]})
    ordn.append(f0); clus.append(f1); names = f0.params.index
rows = []
for n in names[1:]:
    qo, so, dfo = rubin([f.params[n] for f in ordn], [f.bse[n] ** 2 for f in ordn])
    qc, sc, dfc = rubin([f.params[n] for f in clus], [f.bse[n] ** 2 for f in clus])
    rows.append({"term": n.replace("C(crash_with, Treatment('light vehicle'))[T.", "partner: ").replace("C(road4, Treatment('street'))[T.", "road: ")
                 .replace("C(company3, Treatment('waymo'))[T.", "company: ").replace("]", ""),
                 "OR": np.exp(qo), "ordinary p": 2 * stats.norm.sf(abs(qo / so)), "clustered p": 2 * stats.norm.sf(abs(qc / sc)),
                 "SE ratio (clustered / ordinary)": sc / so})
cl = pd.DataFrame(rows)
cl["significance changes"] = (cl["ordinary p"] < 0.05) != (cl["clustered p"] < 0.05)

for nm, df_ in [("cmh", cmh), ("strata", strata), ("clustered", cl)]:
    df_.to_csv(TABLES / f"5c_{nm}.csv", index=False, float_format="%.5g")
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 70)
print(cmh.round(3).to_string(index=False)); print(); print(strata.round(2).to_string(index=False)); print(); print(cl.round(4).to_string(index=False))
