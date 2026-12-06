"""Step 6d: feature selection on the training set: filter, wrapper (backward AIC / BIC, RFECV), stability, logistic assumptions.

Main run on imputed set 1; the backward searches are repeated on the 5 imputed sets and in 5 CV folds.
Tables 6d_*.csv, 6e_*.csv.
"""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.feature_selection import RFECV, f_classif, mutual_info_classif
from sklearn.feature_selection import chi2 as sk_chi2
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from statsmodels.stats.multitest import multipletests

from feature_tools import design, gvif, groups_of, references
from step6_tools import DATA, NUMERIC, SEED, TABLES, cramers_v, strength_with_injury

warnings.filterwarnings("ignore")
FEATS = pd.read_csv(TABLES / "6b_candidates.csv").feature.tolist()
FIXED = ["company_group"]  # confounder of operator, stays in every model
trall = pd.read_csv(DATA / "step6_features_train.csv")
tr = trall[trall.imp == 1].reset_index(drop=True)
refs = references(tr)

# ---------- filter ----------
rows = []
for f in FEATS:
    if f in NUMERIC:
        a, b = tr.loc[tr.y == 1, f], tr.loc[tr.y == 0, f]
        p, test = stats.ttest_ind(a, b, equal_var=False).pvalue, "Welch t"
        mi = mutual_info_classif(tr[[f]], tr.y, discrete_features=False, random_state=SEED)[0]
    else:
        t = pd.crosstab(tr[f], tr.y)
        chi2, p, _, exp = stats.chi2_contingency(t, correction=False)
        test = "chi-square"
        if t.shape == (2, 2) and exp.min() < 5:
            p, test = stats.fisher_exact(t.values)[1], "Fisher"
        mi = mutual_info_classif(pd.factorize(tr[f])[0].reshape(-1, 1), tr.y, discrete_features=True, random_state=SEED)[0]
    rows.append({"feature": f, "test": test, "p": p, "strength (V or |r|)": strength_with_injury(tr, f), "mutual information": mi})
flt = pd.DataFrame(rows)
flt["Holm p"] = multipletests(flt.p, method="holm")[1]

# column level: variance, chi-square (sklearn), ANOVA F, mutual information on the 0/1 and numeric columns
xc = design(tr, FEATS, refs).astype(float)
xmin = (xc - xc.min()) / (xc.max() - xc.min())  # chi2 needs values >= 0
chi_s, chi_p = sk_chi2(xmin, tr.y)
f_s, f_p = f_classif(xc, tr.y)
mi_c = mutual_info_classif(xc, tr.y, discrete_features=[c != "vehicle_age" for c in xc.columns], random_state=SEED)
rng = np.random.default_rng(SEED)
null = np.array([mutual_info_classif(xc, rng.permutation(tr.y.values), discrete_features=[c != "vehicle_age" for c in xc.columns],
                                     random_state=SEED) for _ in range(200)])
cols = pd.DataFrame({"column": xc.columns, "feature": groups_of(xc.columns), "variance": xc.var().values, "share of ones": xc.mean().values,
                     "chi-square": chi_s, "chi-square p": chi_p, "ANOVA F": f_s, "ANOVA F p": f_p, "mutual information": mi_c,
                     "MI 95th percentile of shuffled labels": np.percentile(null, 95, axis=0)})
cols["low variance (< 1% ones)"] = [(c != "vehicle_age") and (s < 0.01 or s > 0.99) for c, s in zip(cols.column, cols["share of ones"])]
cols["MI above chance"] = cols["mutual information"] > cols["MI 95th percentile of shuffled labels"]
cols["chi-square Holm p"] = multipletests(cols["chi-square p"], method="holm")[1]
cols["ANOVA F Holm p"] = multipletests(cols["ANOVA F p"], method="holm")[1]
cols.round(5).to_csv(TABLES / "6d_filter_columns.csv", index=False)
agg = cols.groupby("feature").agg(**{"chi-square Holm p (smallest column)": ("chi-square Holm p", "min"), "ANOVA F Holm p (smallest column)": ("ANOVA F Holm p", "min"),
                                     "MI above chance (any column)": ("MI above chance", "any"), "low variance (all columns)": ("low variance (< 1% ones)", "all")})
flt = flt.merge(agg, left_on="feature", right_index=True)
flt["filter keeps"] = ((flt["Holm p"] < 0.05) | (flt["ANOVA F Holm p (smallest column)"] < 0.05) | flt["MI above chance (any column)"]) & ~flt["low variance (all columns)"]
flt.round(5).to_csv(TABLES / "6d_filter.csv", index=False)
WRAP = [f for f in FEATS if f in set(flt.feature[flt["filter keeps"]]) | set(FIXED)]  # stage 2 sees only the survivors and the fixed feature


# ---------- wrapper: backward elimination ----------
def backward(data, penalty_name, fixed=FIXED):
    """Drop whole features while the criterion falls (AIC: penalty 2, BIC: log n); fixed features stay."""
    pen = 2 if penalty_name == "AIC" else np.log(len(data))
    ref = references(data)
    keep = list(WRAP)

    def crit(cols):
        x = sm.add_constant(design(data, cols, ref), has_constant="add") if cols else np.ones((len(data), 1))
        m = sm.Logit(data.y, x).fit(disp=0, method="lbfgs", maxiter=1000)
        return -2 * m.llf + pen * (m.df_model + 1)

    best = crit(keep)
    while True:
        trials = {f: crit([c for c in keep if c != f]) for f in keep if f not in fixed}
        if not trials:
            break
        f, v = min(trials.items(), key=lambda kv: kv[1])
        if v < best:
            best, keep = v, [c for c in keep if c != f]
        else:
            break
    return set(keep), best


aic_set, aic_v = backward(tr, "AIC")
bic_set, bic_v = backward(tr, "BIC")

# ---------- wrapper: RFECV ----------
cv5 = StratifiedKFold(5, shuffle=True, random_state=SEED)


def rfecv(data):
    x = design(data, WRAP, references(data)).astype(float)
    num = [c for c in x.columns if x[c].nunique() > 2]
    z = x.copy()
    z[num] = (z[num] - z[num].mean()) / z[num].std()
    sel = RFECV(LogisticRegression(max_iter=2000), step=1, cv=cv5, scoring="roc_auc", min_features_to_select=1).fit(z, data.y)
    kept = {c.split("=")[0] for c, s in zip(x.columns, sel.support_) if s}
    return kept, int(sel.n_features_), float(sel.cv_results_["mean_test_score"].max())


rf_set, rf_n, rf_auc = rfecv(tr)
rf_set_all = rf_set | set(FIXED)

# ---------- stability: 5 imputed sets and 5 CV folds ----------
freq = {m: {f: 0 for f in FEATS} for m in ["AIC", "BIC", "RFECV"]}
runs = 0
for i in sorted(trall.imp.unique()):
    d = trall[trall.imp == i].reset_index(drop=True)
    a, b, (r, _, _) = backward(d, "AIC")[0], backward(d, "BIC")[0], rfecv(d)
    runs += 1
    for m, s in [("AIC", a), ("BIC", b), ("RFECV", r | set(FIXED))]:
        for f in s:
            freq[m][f] += 1
freq_sets = pd.DataFrame(freq) / runs
fold_freq = {m: {f: 0 for f in FEATS} for m in ["AIC", "BIC", "RFECV"]}
folds = 0
for a_idx, _ in cv5.split(tr, tr.y):
    d = tr.iloc[a_idx].reset_index(drop=True)
    sa, sb, (sr, _, _) = backward(d, "AIC")[0], backward(d, "BIC")[0], rfecv(d)
    folds += 1
    for m, s in [("AIC", sa), ("BIC", sb), ("RFECV", sr | set(FIXED))]:
        for f in s:
            fold_freq[m][f] += 1
freq_folds = pd.DataFrame(fold_freq) / folds

table = flt[["feature", "Holm p", "strength (V or |r|)", "filter keeps"]].set_index("feature")
table["AIC"], table["BIC"], table["RFECV"] = [table.index.isin(s) for s in (aic_set, bic_set, rf_set_all)]
table["AIC share of 5 sets"], table["BIC share of 5 sets"], table["RFECV share of 5 sets"] = [freq_sets.loc[table.index, m] for m in ["AIC", "BIC", "RFECV"]]
table["AIC share of 5 folds"], table["BIC share of 5 folds"], table["RFECV share of 5 folds"] = [freq_folds.loc[table.index, m] for m in ["AIC", "BIC", "RFECV"]]
table["wrapper votes (of 3)"] = table[["AIC", "BIC", "RFECV"]].sum(axis=1)
table["fixed"] = table.index.isin(FIXED)
table["selected"] = table.fixed | (table["filter keeps"] & (table["wrapper votes (of 3)"] >= 1))  # set A: passed the filter, kept by 1+ wrapper
table["wrapper majority"] = table.fixed | (table["wrapper votes (of 3)"] >= 2)  # set B: kept by 2 of 3 wrappers (wrappers only saw filter survivors)
table.round(3).to_csv(TABLES / "6e_wrapper_and_final.csv")
pd.DataFrame([{"method": "backward AIC", "criterion": aic_v, "features": len(aic_set)}, {"method": "backward BIC", "criterion": bic_v, "features": len(bic_set)},
              {"method": "RFECV (5-fold, AUC)", "criterion": rf_auc, "features": len(rf_set)}]).round(3).to_csv(TABLES / "6e_wrapper_summary.csv", index=False)

# ---------- logistic assumptions (on the selected set + all candidates) ----------
sel = list(table.index[table.selected])
x = design(tr, sel, refs).astype(float)
res = []
res.append({"check": "events per column (142 events)", "value": f"{tr.y.sum() / x.shape[1]:.1f} for {x.shape[1]} columns in the selected set; {tr.y.sum() / design(tr, FEATS, refs).shape[1]:.1f} for all candidates",
            "reading": "below 10 for the full set: penalised models in step 7"})
g = gvif(x)
res.append({"check": "collinearity, largest GVIF^(1/(2 df)) of the selected set", "value": f"{g.gvif_adj.max():.2f}", "reading": "below 2.2: fine"})
if "vehicle_age" in sel:  # Box-Tidwell: does age x log(age + 1) add to the model?
    xb = x.copy(); a1 = tr.vehicle_age + 1
    xb["age_x_log_age"] = a1 * np.log(a1)
    m = sm.Logit(tr.y, sm.add_constant(xb)).fit(disp=0, maxiter=500)
    res.append({"check": "linearity of the log-odds in vehicle age (Box-Tidwell term)", "value": f"p = {m.pvalues['age_x_log_age']:.3f}",
                "reading": "p >= 0.05: a straight line is acceptable" if m.pvalues["age_x_log_age"] >= 0.05 else "p < 0.05: not linear, use a flag or bands"})
m = sm.Logit(tr.y, sm.add_constant(x)).fit(disp=0, maxiter=500)
cook = m.get_influence().cooks_distance[0]
res.append({"check": "largest Cook's distance", "value": f"{cook.max():.3f} (record {int(np.argmax(cook))})", "reading": "below 1: no record drives the fit"})
pd.DataFrame(res).to_csv(TABLES / "6e_logistic_assumptions.csv", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 80)
print(flt.round(4).to_string(index=False)); print(table.round(2).to_string()); print(pd.DataFrame(res).to_string(index=False))
print("RFECV chose", rf_n, "columns; features:", sorted(rf_set), "AUC", round(rf_auc, 3))
