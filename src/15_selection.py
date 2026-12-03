"""Step E, part 2: feature selection (filter, wrapper, embedded) and nested cross-validation."""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests

from feature_tools import NOMINAL, NUMERIC, design, groups_of, parallel_analysis, references

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
SEED, BOOT, KEEP_FREQ = 411, 500, 0.7
CS = np.logspace(-2.5, 1, 20)  # Lasso penalty grid (C = 1 / lambda)
FIXED = ["company_group"]  # kept as a confounder whatever the methods say (decision 0.3)

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = d[d["split"] == "train"].reset_index(drop=True)
CAND = pd.read_csv(TABLES / "14_candidates.csv")["feature"].tolist()


def filter_method(data):
    """Per feature: chi-square (categorical) or Welch t (numeric) p with Holm, strength, mutual information."""
    y = data["y"]
    rows = []
    for f in CAND:
        if f in NUMERIC:
            p = stats.ttest_ind(data.loc[y == 1, f], data.loc[y == 0, f], equal_var=False).pvalue
            strength = abs(stats.pointbiserialr(y, data[f]).statistic)
            mi = mutual_info_classif(data[[f]], y, discrete_features=False, random_state=SEED)[0]
        else:
            t = pd.crosstab(data[f], y)
            chi2, p, _, _ = stats.chi2_contingency(t, correction=False)
            strength = np.sqrt(chi2 / len(data))  # Cramer's V (2 outcome columns)
            mi = mutual_info_classif(pd.factorize(data[f])[0].reshape(-1, 1), y, discrete_features=True)[0]
        rows.append({"feature": f, "p": p, "strength": strength, "mutual_info": mi})
    out = pd.DataFrame(rows)
    out["p_holm"] = multipletests(out["p"], method="holm")[1]
    out["filter"] = (out["p_holm"] < 0.05) | (out["strength"] >= 0.1)
    return out


def backward(data, refs, penalty):
    """Backward elimination of whole features by AIC (penalty 2) or BIC (penalty log n)."""
    y, keep = data["y"], list(CAND)

    def crit(cols):
        x = sm.add_constant(design(data, cols, refs), has_constant="add") if cols else np.ones((len(y), 1))
        m = sm.Logit(y, x).fit(disp=0, method="lbfgs", maxiter=1000)
        return -2 * m.llf + penalty * (m.df_model + 1)

    best = crit(keep)
    while keep:
        trials = {f: crit([c for c in keep if c != f]) for f in keep}
        f, val = min(trials.items(), key=lambda kv: kv[1])
        if val >= best:
            break
        keep.remove(f)
        best = val
    return keep


def lasso(C):
    """L1 logistic on standardized columns."""
    return make_pipeline(StandardScaler(), LogisticRegression(l1_ratio=1.0, solver="liblinear", C=C, max_iter=2000))


def tune_c(x, y, seed):
    """Inner 5-fold CV: C with the best mean AUC, and the smallest C within one SE of it (1-SE rule)."""
    folds = list(StratifiedKFold(5, shuffle=True, random_state=seed).split(x, y))
    auc = np.array([[roc_auc_score(y[te], lasso(C).fit(x[tr_], y[tr_]).decision_function(x[te]))
                     for tr_, te in folds] for C in CS])
    mean, se = auc.mean(axis=1), auc.std(axis=1, ddof=1) / np.sqrt(len(folds))
    best = int(np.argmax(mean))
    one_se = int(np.argmax(mean >= mean[best] - se[best]))  # CS ascending: first hit = strongest penalty
    return CS[best], CS[one_se], mean, se


def frequency(x, y, groups, C, seed, boot):
    """Share of bootstrap samples in which each feature has a non-zero Lasso coefficient."""
    rng = np.random.default_rng(seed)
    hits = pd.Series(0.0, index=list(dict.fromkeys(groups)))
    for _ in range(boot):
        i = rng.integers(0, len(y), len(y))
        coef = lasso(C).fit(x[i], y[i])[-1].coef_[0]
        nz = pd.Series(coef != 0, index=groups).groupby(level=0).any()
        hits[nz.index] += nz.astype(float)
    return hits / boot


def embedded(x, y, groups, seed, boot=BOOT):
    """Lasso at the 1-SE C (selection); also returns the best-AUC C."""
    C, C1, auc, se = tune_c(x, y, seed)
    return (C, C1), (auc, se), frequency(x, y, groups, C1, seed, boot)


def select(data, seed, boot=BOOT):
    """The whole selection procedure on one training set; returns the selected features and details."""
    refs = references(data)
    x_df = design(data, CAND, refs)
    x, y, groups = x_df.to_numpy(), data["y"].to_numpy(), groups_of(x_df.columns)
    filt = filter_method(data)
    aic, bic = backward(data, refs, 2), backward(data, refs, np.log(len(data)))
    C, auc, freq = embedded(x, y, groups, seed, boot)
    table = filt.set_index("feature")
    table["wrapper_aic"] = [f in aic for f in table.index]
    table["wrapper_bic"] = [f in bic for f in table.index]
    table["lasso_freq"] = freq.reindex(table.index)
    table["embedded"] = table["lasso_freq"] >= KEEP_FREQ
    table["votes"] = table[["filter", "wrapper_aic", "embedded"]].sum(axis=1)
    table["selected"] = (table["votes"] >= 2) | table.index.isin(FIXED)
    return table.index[table["selected"]].tolist(), table, C, auc


# 1. Selection on the whole training set: this is the set used in steps F and G
selected, table, (C_best, C_1se), (auc_path, auc_se) = select(tr, SEED)
x_tr = design(tr, CAND, references(tr))
table["lasso_freq_best_c"] = frequency(x_tr.to_numpy(), tr["y"].to_numpy(), groups_of(x_tr.columns), C_best,
                                       SEED, BOOT).reindex(table.index)  # why the 1-SE rule is used
table.reset_index().to_csv(TABLES / "15_selection.csv", index=False)
pd.DataFrame({"C": CS, "inner_cv_auc": auc_path, "se": auc_se, "best": CS == C_best,
              "one_se": CS == C_1se}).to_csv(TABLES / "15_lasso_path.csv", index=False)
print(table.round(4).to_string())
print("selected:", selected, "| Lasso C best:", round(C_best, 4), "1-SE:", round(C_1se, 4))


# 2. Nested CV: the outer folds only score; everything is re-chosen inside each outer training part
def fit_score(model, x_tr, y_tr, x_te, y_te):
    s = model.fit(x_tr, y_tr).decision_function(x_te)
    return roc_auc_score(y_te, s), average_precision_score(y_te, s)


plain = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=np.inf, max_iter=5000))  # no penalty
outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)
scores, picks = [], []
for fold, (a, b) in enumerate(outer.split(tr, tr["y"])):
    otr, ote = tr.iloc[a].reset_index(drop=True), tr.iloc[b].reset_index(drop=True)
    sel, _, (C, _), _ = select(otr, SEED + fold, boot=200)
    refs = references(otr)
    x_all_tr, x_all_te = design(otr, CAND, refs), design(ote, CAND, refs)
    x_sel_tr, x_sel_te = design(otr, sel, refs), design(ote, sel, refs)
    ytr, yte = otr["y"].to_numpy(), ote["y"].to_numpy()
    z = StandardScaler().fit(x_all_tr).transform(x_all_tr)
    k_pc = parallel_analysis(z, np.random.default_rng(SEED + fold))[0]
    pca = make_pipeline(StandardScaler(), PCA(n_components=k_pc), LogisticRegression(C=np.inf, max_iter=5000))
    for name, model, xa, xb in [("all features", plain(), x_all_tr, x_all_te),
                                ("selected features", plain(), x_sel_tr, x_sel_te),
                                (f"PCA components", pca, x_all_tr, x_all_te),
                                ("Lasso (all features)", lasso(C), x_all_tr, x_all_te)]:
        auc, ap = fit_score(model, xa.to_numpy(), ytr, xb.to_numpy(), yte)
        scores.append({"fold": fold, "model": name, "auc": auc, "avg_precision": ap,
                       "n_inputs": k_pc if name.startswith("PCA") else xa.shape[1]})
    picks.append({f: f in sel for f in CAND} | {"fold": fold, "C": C, "pca_components": k_pc})
    print(f"fold {fold}: {sel}, C {C:.3f}, PCs {k_pc}")

scores = pd.DataFrame(scores)
scores.to_csv(TABLES / "15_nested_cv_folds.csv", index=False)
summary = scores.groupby("model", sort=False).agg(auc_mean=("auc", "mean"), auc_sd=("auc", "std"),
                                                  ap_mean=("avg_precision", "mean"), ap_sd=("avg_precision", "std"),
                                                  inputs_median=("n_inputs", "median")).reset_index()


def corrected_t(diff, n_train, n_test):
    """Nadeau-Bengio corrected t-test for repeated CV: the folds overlap, so the variance is inflated."""
    j = len(diff)
    var = diff.var(ddof=1) * (1 / j + n_test / n_train)
    t = diff.mean() / np.sqrt(var)
    return t, 2 * stats.t.sf(abs(t), j - 1)


wide = scores.pivot(index="fold", columns="model", values="auc")
n_te = len(tr) // 5
for i, m in enumerate(summary["model"]):
    diff = wide[m] - wide["all features"]
    t, p = corrected_t(diff, len(tr) - n_te, n_te) if m != "all features" else (np.nan, np.nan)
    summary.loc[i, ["auc_diff_vs_all", "t_corrected", "p_corrected"]] = [diff.mean(), t, p]
summary.to_csv(TABLES / "15_nested_cv.csv", index=False)
picks = pd.DataFrame(picks)
stability = picks[CAND].mean().rename("share_of_outer_folds").reset_index().rename(columns={"index": "feature"})
stability.to_csv(TABLES / "15_stability.csv", index=False)
picks.to_csv(TABLES / "15_nested_cv_picks.csv", index=False)
print(summary.round(3).to_string())
print(stability.round(2).to_string())
print("base rate (average precision of a random score):", round(tr["y"].mean(), 3))
