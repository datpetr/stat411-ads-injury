"""Step D, part 7: interactions (test plan, item 7.8). Does a result change size or flip direction in a subgroup?"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.multitest import multipletests

from confirm_tests import odds_ratio, prepare

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv", keep_default_na=False, na_values=[""])
k = prepare(d)
k["company"] = np.where(k["reporting_entity"] == "Waymo LLC", "Waymo", "other")
k["stopped"] = np.where(k["speed_mph"] == 0, "stopped", "moving")
k["year"] = k["inc_year"].astype(str)
MIN_INJ = 5


def gail_simon(log_or, se):
    """Gail-Simon test of a qualitative (crossover) interaction between strata."""
    z2 = (np.asarray(log_or) / np.asarray(se)) ** 2
    q = min(z2[np.asarray(log_or) > 0].sum(), z2[np.asarray(log_or) < 0].sum())
    m = len(z2)
    return sum(stats.binom.pmf(i, m - 1, 0.5) * stats.chi2.sf(q, i) for i in range(1, m)), q


def table(g):
    """2 x 2 table: rows exposed / not, columns injury / no injury."""
    x, y = g["_x"], g["y"]
    return np.array([[(x & (y == 1)).sum(), (x & (y == 0)).sum()],
                     [(~x & (y == 1)).sum(), (~x & (y == 0)).sum()]], dtype=float)


cars = k[k["crash_with"] == "Light vehicle"]
road = k[k["roadway_type"].notna()]
RESULTS = [  # name, data, exposure, variables that define the result (not used as strata)
    ("vulnerable road user", k, k["crash_with"] == "Vulnerable road user", {"crash_with"}),
    ("parking", road, road["road_group"] == "Parking", {"road_group"}),
    ("2+ ADS contact areas, all", k, k["n_sv_contact"] >= 2, set()),
    ("2+ ADS contact areas, light vehicle", cars, cars["n_sv_contact"] >= 2, {"crash_with"}),
    ("2+ partner contact areas, all", k, k["n_cp_contact"] >= 2, set()),
    ("2+ partner contact areas, light vehicle", cars, cars["n_cp_contact"] >= 2, {"crash_with"}),
]
STRATA = ["company", "crash_with", "road_group", "stopped", "year"]

summary, strata_rows = [], []
for name, data, flag, skip in RESULTS:
    data = data.assign(_x=flag.astype(bool))
    crude = odds_ratio(table(data))[0]
    for by in STRATA:
        if by in skip:
            continue
        used, logs, ses, flips = [], [], [], 0
        for level, g in data.dropna(subset=[by]).groupby(by):
            t = table(g)
            ok = t[:, 0].sum() >= MIN_INJ and (t.sum(axis=1) > 0).all()
            or_, lo, hi = odds_ratio(t)
            flip = ok and ((crude > 1 and hi < 1) or (crude < 1 and lo > 1))
            strata_rows.append({"result": name, "stratum_by": by, "stratum": level, "records": int(t.sum()),
                                "injuries": int(t[:, 0].sum()), "exposed": int(t[0].sum()),
                                "exposed_injured": int(t[0, 0]), "or": or_, "or_low": lo, "or_high": hi,
                                "used": ok, "flip": flip})
            if ok:
                c = t + 0.5 * (t.min() == 0)
                used.append(t)
                logs.append(np.log(or_))
                ses.append(np.sqrt((1 / c).sum()))
                flips += flip
        row = {"result": name, "stratum_by": by, "crude_or": crude, "strata_used": len(used),
               "strata_flipped": flips, "strata_or_range": f"{np.exp(min(logs)):.2f} to {np.exp(max(logs)):.2f}"
               if logs else ""}
        if len(used) >= 2:
            row["breslow_day_p"] = StratifiedTable(used).test_equal_odds().pvalue
            row["gail_simon_p"], row["gail_simon_q"] = gail_simon(logs, ses)
        summary.append(row)

res = pd.DataFrame(summary)
tested = res["breslow_day_p"].notna()
res.loc[tested, "breslow_day_holm"] = multipletests(res.loc[tested, "breslow_day_p"], method="holm")[1]
res.loc[tested, "gail_simon_holm"] = multipletests(res.loc[tested, "gail_simon_p"], method="holm")[1]
res["verdict"] = np.select(
    [res["strata_flipped"] > 0, res["gail_simon_holm"] < 0.05, res["breslow_day_holm"] < 0.05, ~tested],
    ["flip in a stratum", "crossover (Gail-Simon)", "size differs, direction holds", "fewer than 2 usable strata"],
    "no interaction found")
res.to_csv(TABLES / "13_interactions.csv", index=False)
pd.DataFrame(strata_rows).to_csv(TABLES / "13_interaction_strata.csv", index=False)
pd.set_option("display.width", 250)
print(res.round(4).to_string(index=False))

# Blocked means: injury x block interaction (robust Wald test)
block_rows = []
for name, data, col, block in [("model year", k, "model_year", "reporting_entity"),
                               ("moving speed", k[k["speed_mph"] > 0], "speed_mph", "roadway_type")]:
    data = data.dropna(subset=[block])
    counts = data.groupby([block, "y"]).size().unstack(fill_value=0)
    keep = counts.index[(counts.min(axis=1) >= 2)]
    sub = data[data[block].isin(keep)]
    fit = smf.ols(f"{col} ~ C(y) * C({block})", sub).fit(cov_type="HC3")
    terms = [p for p in fit.params.index if ":" in p]
    w = fit.wald_test(" = 0, ".join(terms) + " = 0", scalar=True)
    by_block = sub.groupby(block).apply(lambda g: g.loc[g["y"] == 1, col].mean() - g.loc[g["y"] == 0, col].mean())
    block_rows.append({"variable": name, "block": block, "blocks_used": len(keep), "records": len(sub),
                       "wald_chi2": float(w.statistic), "df": int(w.df_denom) if False else len(terms),
                       "p": float(w.pvalue),
                       "difference_by_block": "; ".join(f"{b}: {v:+.2f} (n = {int(counts.loc[b].sum())})"
                                                        for b, v in by_block.items())})
blk = pd.DataFrame(block_rows)
blk.to_csv(TABLES / "13_block_interactions.csv", index=False)
print("\n", blk.round(4).to_string(index=False))

# Follow-up of the model-year interaction: Welch t with and without Zoox, and within Waymo, in both files
my = []
for source in ["current", "archive"]:
    f = prepare(pd.read_csv(ROOT / f"data/processed/sgo_ads_clean_{source}.csv", keep_default_na=False,
                            na_values=[""])).dropna(subset=["model_year"])
    for label, sub in [("all companies", f), ("without Zoox", f[f["reporting_entity"] != "Zoox, Inc."]),
                       ("Zoox only", f[f["reporting_entity"] == "Zoox, Inc."]),
                       ("Waymo only", f[f["reporting_entity"] == "Waymo LLC"])]:
        g1, g0 = sub.loc[sub["y"] == 1, "model_year"], sub.loc[sub["y"] == 0, "model_year"]
        tt = stats.ttest_ind(g1, g0, equal_var=False)
        my.append({"file": source, "records": label, "injury_n": len(g1), "no_injury_n": len(g0),
                   "injury_rate": len(g1) / len(sub), "difference": g1.mean() - g0.mean(), "welch_p": tt.pvalue})
my = pd.DataFrame(my)
my.to_csv(TABLES / "13_model_year_by_company.csv", index=False)
print("\n", my.round(4).to_string(index=False))
