"""Step D, part 4: Simpson's paradox check. Crude odds ratio against odds ratios within strata of a confounder."""
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.contingency_tables import StratifiedTable

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
d = pd.read_csv(ROOT / "data/processed/sgo_ads_clean_current.csv",
                keep_default_na=False, na_values=[""])
k = d.dropna(subset=["injury"]).copy()
k["y"] = (k["injury"] == "yes").astype(int)
k["company"] = np.where(k["reporting_entity"] == "waymo llc", "Waymo", "other")
k["parking"] = k["roadway_type"].isin(["parking lot", "parking garage"]).astype(float)
k.loc[k["roadway_type"].isna(), "parking"] = np.nan  # one record with unknown road type
k["vru"] = k["crash_with"] == "vulnerable road user"
k["sv2"], k["cp2"] = k["n_sv_contact"] >= 2, k["n_cp_contact"] >= 2
k["stopped"] = k["speed_mph"] == 0
cars = k[k["crash_with"] == "light vehicle"]
MIN_INJ = 5  # strata with fewer injuries are shown but not interpreted


def table(data, flag):
    """2 x 2 table: rows exposed / not, columns injury / no injury."""
    f = data[flag].astype(bool)
    y = data["y"]
    return np.array([[(f & (y == 1)).sum(), (f & (y == 0)).sum()],
                     [(~f & (y == 1)).sum(), (~f & (y == 0)).sum()]], dtype=float)


def odds(t):
    """Odds ratio and Woolf 95% interval, with 0.5 added to every cell only if a cell is 0."""
    c = t + 0.5 * (t.min() == 0)
    or_ = c[0, 0] * c[1, 1] / (c[0, 1] * c[1, 0])
    se = np.sqrt((1 / c).sum())
    return or_, np.exp(np.log(or_) - 1.96 * se), np.exp(np.log(or_) + 1.96 * se)


rows, strata_rows = [], []
CHECKS = [("vulnerable road user", k, "vru", "company"),
          ("parking (lot or garage)", k.dropna(subset=["parking"]), "parking", "company"),
          ("parking (lot or garage)", k.dropna(subset=["parking"]), "parking", "crash_with"),
          ("2+ ADS contact areas, light vehicles", cars, "sv2", "company"),
          ("2+ partner contact areas, light vehicles", cars, "cp2", "company"),
          ("speed 0", k, "stopped", "company"),
          ("speed 0", k, "stopped", "crash_with")]
for name, data, flag, by in CHECKS:
    crude, c_lo, c_hi = odds(table(data, flag))
    usable, reversed_ = [], []
    for level, g in data.groupby(by):
        t = table(g, flag)
        ok = t[:, 0].sum() >= MIN_INJ and (t.sum(axis=1) > 0).all()
        or_s, lo, hi = odds(t)
        # reversal: the stratum interval excludes 1 on the other side of the crude odds ratio
        rev = ok and ((crude > 1 and hi < 1) or (crude < 1 and lo > 1))
        strata_rows.append({"exposure": name, "stratum_by": by, "stratum": level, "records": int(t.sum()),
                            "injuries": int(t[:, 0].sum()), "exposed": int(t[0].sum()),
                            "exposed_injured": int(t[0, 0]), "or": or_s, "or_low": lo, "or_high": hi,
                            "interpreted": ok, "reversed": rev})
        if ok:
            usable.append(t)
            reversed_.append(rev)
    st = StratifiedTable(usable) if len(usable) >= 2 else None
    pooled = st.oddsratio_pooled if st else np.nan
    rows.append({"exposure": name, "stratum_by": by, "crude_or": crude, "crude_low": c_lo, "crude_high": c_hi,
                 "mh_or": pooled, "mh_low": st.oddsratio_pooled_confint()[0] if st else np.nan,
                 "mh_high": st.oddsratio_pooled_confint()[1] if st else np.nan,
                 "change_pct": 100 * (pooled - crude) / crude if st else np.nan,
                 "breslow_day_p": st.test_equal_odds().pvalue if st else np.nan,
                 "strata_used": len(usable), "strata_reversed": int(sum(reversed_)),
                 "simpson": bool(any(reversed_)),
                 "confounding_10pct": bool(st and abs(pooled - crude) / crude > 0.10)})
res = pd.DataFrame(rows)
res.to_csv(TABLES / "10_simpson.csv", index=False)
strata = pd.DataFrame(strata_rows)
strata.to_csv(TABLES / "10_simpson_strata.csv", index=False)
pd.set_option("display.width", 220)
print(res.round(3).to_string(index=False))
print()
print(strata.round(3).to_string(index=False))
