"""Step 8.4: comparisons on the saved test predictions (no rescoring).

1. Paired DeLong test of each model's AUC against the final model (Ridge, Full), Holm over the comparisons.
2. McNemar's exact test: each balanced version of Ridge against the imbalanced Ridge, on the test labels, Holm.
3. Cross-validation against test: test AUC next to the nested-CV mean and SD of the same configuration.
Tables 8d_delong.csv, 8d_mcnemar.csv, 8d_cv_vs_test.csv.
"""
import numpy as np
import pandas as pd
from scipy import stats

from step6_tools import TABLES
from step7_tools import holm

FINAL = "Ridge, Full"


def components(y, p):
    """AUC and DeLong structural components (per positive, per negative)."""
    pos, neg = p[y == 1], p[y == 0]
    gt = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    return gt.mean(), gt.mean(1), gt.mean(0)


def delong_paired(y, p1, p2):
    a1, v10a, v01a = components(y, p1)
    a2, v10b, v01b = components(y, p2)
    m, n = len(v10a), len(v01a)
    s10, s01 = np.cov(v10a, v10b), np.cov(v01a, v01b)
    var = (s10[0, 0] + s10[1, 1] - 2 * s10[0, 1]) / m + (s01[0, 0] + s01[1, 1] - 2 * s01[0, 1]) / n
    z = (a1 - a2) / np.sqrt(var)
    return a1 - a2, z, 2 * stats.norm.sf(abs(z))


pred = pd.read_csv(TABLES / "8c_test_predictions.csv")
y = pred.y.to_numpy()
names = [c[3:] for c in pred.columns if c.startswith("p: ")]

# 1. DeLong against the final model
rows = [{"model": nm, "AUC": components(y, pred[f"p: {nm}"].to_numpy())[0], "AUC difference from final": (d := delong_paired(y, pred[f"p: {nm}"].to_numpy(), pred[f"p: {FINAL}"].to_numpy()))[0],
         "z": d[1], "p": d[2]} for nm in names if nm != FINAL]
dl = pd.DataFrame(rows)
dl["Holm p"] = holm(dl.p.to_numpy())
dl.round(4).to_csv(TABLES / "8d_delong.csv", index=False)

# 2. McNemar, balanced against imbalanced Ridge
base = pred[f"label: {FINAL}"].to_numpy()
mc = []
for v in ["Class weights", "SMOTE-NC", "ROSE"]:
    lab = pred[f"label: {FINAL}, {v}"].to_numpy()
    b, c = int(((base == 1) & (lab == 0)).sum()), int(((base == 0) & (lab == 1)).sum())
    mc.append({"version": v, "called injured only by imbalanced": b, "called injured only by balanced": c,
               "p (exact)": stats.binomtest(b, b + c, 0.5).pvalue if b + c else 1.0})
mc = pd.DataFrame(mc)
mc["Holm p"] = holm(mc["p (exact)"].to_numpy())
mc.round(4).to_csv(TABLES / "8d_mcnemar.csv", index=False)

# 3. CV against test
c7 = pd.read_csv(TABLES / "7c_cv_scores.csv").query("rule == 'best' and model != 'No penalty'")
c8 = pd.read_csv(TABLES / "8a_cv_reduction.csv").set_index("model")
c6 = pd.read_csv(TABLES / "7d_scores.csv").query("model == 'Ridge'").set_index("version")
cv = {}
for _, r in c7.iterrows():
    cv[f"{r.model}, {r.input}"] = (r["AUC mean"], r["AUC std"])
for nm, r in c8.iterrows():
    cv[nm] = (r["AUC mean"], r["AUC std"])
for v in ["Class weights", "SMOTE-NC", "ROSE"]:
    cv[f"{FINAL}, {v}"] = (c6.loc[v, "AUC mean"], c6.loc[v, "AUC std"])
sc = pd.read_csv(TABLES / "8c_test_scores.csv").set_index("model")
ct = pd.DataFrame([{"model": nm, "CV AUC": cv[nm][0], "CV SD": cv[nm][1], "test AUC": sc.loc[nm, "AUC"], "test low": sc.loc[nm, "AUC low"], "test high": sc.loc[nm, "AUC high"],
                    "(test - CV) / SD": (sc.loc[nm, "AUC"] - cv[nm][0]) / cv[nm][1],
                    "CV mean inside test interval": bool(sc.loc[nm, "AUC low"] <= cv[nm][0] <= sc.loc[nm, "AUC high"])} for nm in names])
ct.round(4).to_csv(TABLES / "8d_cv_vs_test.csv", index=False)
print(dl.round(3).to_string()); print(mc.round(3).to_string()); print(ct.round(3).to_string())
