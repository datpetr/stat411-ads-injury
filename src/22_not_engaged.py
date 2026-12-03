"""Sensitivity check: the step G models without the records whose ADS was verified not engaged."""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from feature_tools import design, references
from model_tools import SELECTED, SEED, delong_ci, delong_test, fit_tuned, metrics, model, prepare

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
CONFIGS = [("selected", "none"), ("all", "none"), ("PCA", "none"), ("all", "Ridge"), ("all", "Lasso"),
           ("all", "Elastic Net")]
name = lambda inp, pen: f"{pen} (all)" if pen != "none" else f"logistic ({inp})"

# Engagement status from the latest version of each report, as in src/11_robustness.py
raw = pd.read_csv(ROOT / "data/raw/SGO-2021-01_Incident_Reports_ADS_current.csv", dtype=str, keep_default_na=False)
raw["_v"] = raw["Report Version"].astype(int)
status = raw.sort_values("_v").drop_duplicates("Report ID", keep="last").set_index("Report ID")["Engagement Status"]

d = prepare(pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv"))
d["not_engaged"] = d["report_id"].map(status).eq("Verified Not Engaged")
print(d.groupby("split")["not_engaged"].agg(["sum", "size"]), "\ninjuries among them:",
      int(d.loc[d["not_engaged"], "y"].sum()))
tr, te = d[d["split"] == "train"].reset_index(drop=True), d[d["split"] == "test"].reset_index(drop=True)
tr2, te2 = tr[~tr["not_engaged"]].reset_index(drop=True), te[~te["not_engaged"]].reset_index(drop=True)
y2 = te2["y"].to_numpy()

# Each model fitted twice (all training records, engaged only), both scored on the engaged test records
rows = []
for inp, pen in CONFIGS:
    p = {}
    for label, train in [("main", tr), ("rerun", tr2)]:
        pipe, grid = model(inp, pen, "none", seed=SEED)
        best, _, thr = fit_tuned(pipe, grid, train, train["y"].to_numpy(), seed=SEED)
        p[label] = best.predict_proba(te2)[:, 1]
        m = metrics(y2, p[label], thr)
        rows.append({"model": name(inp, pen), "fit": label, "train_records": len(train),
                     "auc": delong_ci(y2, p[label])[0], **{k: m[k] for k in ["sensitivity", "specificity", "kappa"]}})
    diff, z, pv = delong_test(y2, p["rerun"], p["main"])
    rows[-1].update({"auc_difference": diff, "delong_p": pv})
res = pd.DataFrame(rows)
res.insert(3, "test_records", len(te2))
res.to_csv(TABLES / "22_not_engaged_test.csv", index=False)
print(res.round(3).to_string())

# Odds ratios of the selected logistic model with and without these records
refs = references(tr)
out = []
for label, train in [("main", tr), ("rerun", tr2)]:
    fit = sm.Logit(train["y"].to_numpy(), sm.add_constant(design(train, SELECTED, refs))).fit(disp=0, method="newton")
    ci = np.exp(fit.conf_int())
    out.append(pd.DataFrame({"odds_ratio": np.exp(fit.params), "or_low": ci[0], "or_high": ci[1],
                             "p": fit.pvalues}).add_suffix(f"_{label}"))
ors = pd.concat(out, axis=1)
ors["same_direction"] = np.sign(np.log(ors["odds_ratio_main"])) == np.sign(np.log(ors["odds_ratio_rerun"]))
ors["same_significance"] = (ors["p_main"] < 0.05) == (ors["p_rerun"] < 0.05)
ors.to_csv(TABLES / "22_not_engaged_or.csv", index_label="term")
print(ors.round(3).to_string())
