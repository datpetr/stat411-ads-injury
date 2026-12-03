"""Step E, part 4: FAMD, LDA and kernel PCA as model inputs, scored with the same nested CV as part 2."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA, KernelPCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_tools import NOMINAL, design, parallel_analysis, references

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
SEED = 411
GAMMAS, N_COMP = [0.001, 0.003, 0.01, 0.05, 0.1], [2, 5, 10, 20, 40]  # first grid: best at its edge

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = d[d["split"] == "train"].reset_index(drop=True)
CAND = pd.read_csv(TABLES / "14_candidates.csv")["feature"].tolist()
NOM = [c for c in CAND if c in NOMINAL]
NUM = [c for c in CAND if c not in NOMINAL]


class FAMD(BaseEstimator, TransformerMixin):
    """FAMD: numeric columns standardized, each level as 0/1 divided by sqrt(share) and centred, then PCA.
    The number of components is chosen by parallel analysis on the training data."""

    def __init__(self, seed=SEED):
        self.seed = seed

    def _matrix(self, data):
        num = (data[NUM].to_numpy(float) - self.mean_) / self.sd_
        ind = np.column_stack([(data[c] == lv).to_numpy(float) for c, lv in self.levels_])
        return np.column_stack([num, (ind - self.share_) / np.sqrt(self.share_)])

    def fit(self, data, y=None):
        self.mean_, self.sd_ = data[NUM].mean().to_numpy(), data[NUM].std(ddof=0).to_numpy()
        self.levels_ = [(c, lv) for c in NOM for lv in sorted(data[c].unique())]
        self.share_ = np.array([(data[c] == lv).mean() for c, lv in self.levels_])
        m = self._matrix(data)
        self.k_ = max(1, parallel_analysis_cov(m, np.random.default_rng(self.seed)))
        self.pca_ = PCA().fit(m)
        return self

    def transform(self, data):
        return self.pca_.transform(self._matrix(data))[:, :self.k_]


def parallel_analysis_cov(m, rng, reps=100):
    """Parallel analysis on the covariance matrix (FAMD weights must not be undone by standardizing)."""
    eig = np.sort(np.linalg.eigvalsh(np.cov(m, rowvar=False)))[::-1]
    null = np.array([np.sort(np.linalg.eigvalsh(np.cov(np.column_stack([rng.permutation(c) for c in m.T]),
                                                       rowvar=False)))[::-1] for _ in range(reps)])
    above = eig > np.percentile(null, 95, axis=0)
    return int(np.argmin(above)) if not above.all() else len(eig)


class Design(BaseEstimator, TransformerMixin):
    """Dummy design with reference levels taken from the training data of each fold."""

    def fit(self, data, y=None):
        self.refs_ = references(data)
        self.columns_ = design(data, CAND, self.refs_).columns
        return self

    def transform(self, data):  # a level missing from a small fold becomes a column of zeros
        return design(data, CAND, self.refs_).reindex(columns=self.columns_, fill_value=0.0).to_numpy()


def logit():
    return LogisticRegression(C=np.inf, max_iter=5000)


def models(seed):
    """The models compared here; the kernel PCA settings are tuned by inner CV on AUC."""
    inner = StratifiedKFold(5, shuffle=True, random_state=seed)
    kpca = GridSearchCV(make_pipeline(Design(), StandardScaler(), KernelPCA(kernel="rbf"), logit()),
                        {"kernelpca__gamma": GAMMAS, "kernelpca__n_components": N_COMP},
                        scoring="roc_auc", cv=inner, error_score="raise")
    return {"all features": make_pipeline(Design(), StandardScaler(), logit()),
            "FAMD": make_pipeline(FAMD(seed), logit()),
            "LDA (1 dimension)": make_pipeline(Design(), StandardScaler(),
                                               LinearDiscriminantAnalysis(n_components=1), logit()),
            "kernel PCA": kpca}


# Nested CV: the same outer folds as src/15_selection.py
outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)
rows = []
for fold, (a, b) in enumerate(outer.split(tr, tr["y"])):
    otr, ote = tr.iloc[a].reset_index(drop=True), tr.iloc[b].reset_index(drop=True)
    for name, m in models(SEED + fold).items():
        s = m.fit(otr, otr["y"]).decision_function(ote)
        extra = {}
        if name == "FAMD":
            extra["n_inputs"] = m[0].k_
        if name == "kernel PCA":
            extra = {"gamma": m.best_params_["kernelpca__gamma"], "n_inputs": m.best_params_["kernelpca__n_components"]}
        rows.append({"fold": fold, "model": name, "auc": roc_auc_score(ote["y"], s),
                     "avg_precision": average_precision_score(ote["y"], s), **extra})
    print(f"fold {fold} done")
folds = pd.DataFrame(rows)
folds.to_csv(TABLES / "17_nested_cv_folds.csv", index=False)

# Check: the all-features scores must equal those of src/15_selection.py (same folds)
old = pd.read_csv(TABLES / "15_nested_cv_folds.csv")
same = np.allclose(old.loc[old["model"] == "all features", "auc"].to_numpy(),
                   folds.loc[folds["model"] == "all features", "auc"].to_numpy())
print("same outer folds as step 4b:", same)
both = pd.concat([old[old["model"] == "PCA components"], folds])


def corrected_t(diff, n_train, n_test):
    """Nadeau-Bengio corrected t-test for repeated CV."""
    var = diff.var(ddof=1) * (1 / len(diff) + n_test / n_train)
    t = diff.mean() / np.sqrt(var)
    return t, 2 * stats.t.sf(abs(t), len(diff) - 1)


wide = both.pivot(index="fold", columns="model", values="auc")
n_te = len(tr) // 5
summary = []
for m in ["all features", "PCA components", "FAMD", "LDA (1 dimension)", "kernel PCA"]:
    g = both[both["model"] == m]
    t, p = corrected_t(wide[m] - wide["all features"], len(tr) - n_te, n_te) if m != "all features" else (np.nan,) * 2
    summary.append({"model": m, "auc_mean": g["auc"].mean(), "auc_sd": g["auc"].std(), "ap_mean": g["avg_precision"].mean(),
                    "inputs_median": g["n_inputs"].median() if "n_inputs" in g and g["n_inputs"].notna().any() else np.nan,
                    "auc_diff_vs_all": (wide[m] - wide["all features"]).mean(), "t_corrected": t, "p_corrected": p})
summary = pd.DataFrame(summary)
summary.loc[summary["model"] == "all features", "inputs_median"] = 20
summary.loc[summary["model"] == "LDA (1 dimension)", "inputs_median"] = 1
summary.to_csv(TABLES / "17_nested_cv.csv", index=False)
print(summary.round(3).to_string())
print(folds.groupby("model")[["gamma", "n_inputs"]].agg(lambda s: s.value_counts().to_dict()).dropna(how="all"))

# Whole training set: FAMD variance and contributions, LDA coefficients and Box's M, best kernel setting
famd = FAMD().fit(tr)
var = famd.pca_.explained_variance_ratio_
pd.DataFrame({"dimension": np.arange(1, len(var) + 1), "share": var, "cumulative": np.cumsum(var)}).to_csv(
    TABLES / "17_famd_variance.csv", index=False)
names = NUM + [f"{c}={lv}" for c, lv in famd.levels_]
contrib = pd.DataFrame(famd.pca_.components_[:2].T ** 2 * 100, index=names, columns=["dim1_pct", "dim2_pct"])
contrib.round(2).to_csv(TABLES / "17_famd_contributions.csv")
print("FAMD components:", famd.k_, "| share:", np.round(var[:famd.k_].sum(), 3), "| dim1, dim2:", np.round(var[:2], 3))
print(contrib.sort_values("dim1_pct", ascending=False).head(6).round(1))

x = Design().fit(tr).transform(tr)
cols = design(tr, CAND, references(tr)).columns
z = StandardScaler().fit_transform(x)
y = tr["y"].to_numpy()
lda = LinearDiscriminantAnalysis(n_components=1).fit(z, y)
ld = lda.transform(z)[:, 0]
structure = [np.corrcoef(z[:, j], ld)[0, 1] for j in range(z.shape[1])]  # correlation of each input with LD1
pd.DataFrame({"column": cols, "coefficient": lda.scalings_[:, 0], "structure_r": structure}).round(3).to_csv(
    TABLES / "17_lda.csv", index=False)


def box_m(z, y):
    """Box's M test of equal covariance matrices (chi-square approximation)."""
    g = [z[y == v] for v in (0, 1)]
    n, p, k = np.array([len(a) for a in g]), z.shape[1], 2
    s = [np.cov(a, rowvar=False) for a in g]
    sp = sum((ni - 1) * si for ni, si in zip(n, s)) / (n.sum() - k)
    logdet = lambda m: np.linalg.slogdet(m)[1]
    m = (n.sum() - k) * logdet(sp) - sum((ni - 1) * logdet(si) for ni, si in zip(n, s))
    c = (2 * p ** 2 + 3 * p - 1) / (6 * (p + 1) * (k - 1)) * (sum(1 / (n - 1)) - 1 / (n.sum() - k))
    df = p * (p + 1) * (k - 1) / 2
    return m * (1 - c), df, stats.chi2.sf(m * (1 - c), df)


bm = box_m(z, y)
shap = [stats.shapiro(ld[y == v]).pvalue for v in (0, 1)]
pd.DataFrame([{"box_m_chi2": bm[0], "df": bm[1], "p": bm[2], "shapiro_ld1_no_injury": shap[0],
               "shapiro_ld1_injury": shap[1], "ld1_mean_no_injury": ld[y == 0].mean(),
               "ld1_mean_injury": ld[y == 1].mean()}]).to_csv(TABLES / "17_lda_assumptions.csv", index=False)
print("Box's M:", np.round(bm, 4), "| Shapiro LD1:", np.round(shap, 4))

kp = models(SEED)["kernel PCA"].fit(tr, tr["y"])
pd.DataFrame(kp.cv_results_)[["param_kernelpca__gamma", "param_kernelpca__n_components", "mean_test_score",
                              "std_test_score"]].to_csv(TABLES / "17_kernel_pca_tuning.csv", index=False)
print("kernel PCA best:", kp.best_params_, round(kp.best_score_, 3))
kz = KernelPCA(kernel="rbf", gamma=kp.best_params_["kernelpca__gamma"], n_components=2).fit_transform(z)

# Figure: FAMD map, LDA axis by injury, kernel PCA map
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
f2 = famd.pca_.transform(famd._matrix(tr))[:, :2]
fig, ax = plt.subplots(1, 3, figsize=(8, 2.6))
for a, e, title in [(ax[0], f2, f"FAMD (dims 1-2: {var[0]:.0%}, {var[1]:.0%})"),
                    (ax[2], kz, f"kernel PCA (RBF, gamma {kp.best_params_['kernelpca__gamma']})")]:
    a.scatter(*e[y == 0].T, s=8, c="#c9c9c9", lw=0, label="no injury")
    a.scatter(*e[y == 1].T, s=2, c="#c0392b", lw=0, alpha=0.6, label="injury")
    a.set_title(title, fontsize=7)
    a.set_xticks([])
    a.set_yticks([])
bins = np.linspace(ld.min(), ld.max(), 40)
ax[1].hist(ld[y == 0], bins=bins, density=True, color="#c9c9c9", label="no injury")
ax[1].hist(ld[y == 1], bins=bins, density=True, color="#c0392b", alpha=0.6, label="injury")
ax[1].set_title("LDA: the one discriminant axis", fontsize=7)
ax[1].set_xlabel("LD1")
ax[1].legend(frameon=False, fontsize=6)
fig.tight_layout()
fig.savefig(FIG / "17_methods.pdf")
fig.savefig(FIG / "17_methods.png", dpi=200)
