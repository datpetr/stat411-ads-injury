"""Step 6i: dimension reduction on the 7 selected features (training set, imputed set 1): PCA, FAMD, LDA, t-SNE, UMAP.

PCA: z-scored dummy design. FAMD: numbers z-scored, every category level weighted by 1/sqrt(share), then PCA (mixed data).
LDA: one supervised axis (shrinkage). t-SNE and UMAP: Gower distance (categories match or not, numbers by range), pictures only.
Model-input check: logistic regression on the components, 5-fold CV repeated 3 times, everything refitted inside each training fold.
Replaces step6f (Euclidean distance on dummies). Tables 6i_*.csv, figures step6_features/6i_*.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import umap
from matplotlib.colors import LinearSegmentedColormap
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.preprocessing import StandardScaler

from feature_tools import design, parallel_analysis, references
from step6_tools import DATA, FIGS, NOMINAL, SEED, TABLES

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 10, "figure.titlesize": 12})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
final = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
SEL = list(final.index[final.selected])
CAT = [f for f in SEL if f in NOMINAL or f in ["ads_2plus", "cp_2plus", "night"]]
NUM = [f for f in SEL if f not in CAT]
tr = pd.read_csv(DATA / "step6_features_train.csv"); tr = tr[tr.imp == 1].reset_index(drop=True)
te = pd.read_csv(DATA / "step6_features_test.csv"); te = te[te.imp == 1].reset_index(drop=True)
y = tr.y.to_numpy()


# ---------- the transformers ----------
class Dummy:
    """z-scored dummy design (reference levels and scaling from the fitting data)."""

    def fit(self, d):
        self.refs = references(d)
        x = design(d, SEL, self.refs).astype(float)
        self.cols, self.sc = x.columns, StandardScaler().fit(x)
        return self

    def transform(self, d):
        return self.sc.transform(design(d, SEL, self.refs).astype(float).reindex(columns=self.cols, fill_value=0.0))


class FAMD:
    """Numbers z-scored; each level of each categorical feature as 0/1 centred and divided by sqrt(share); then PCA."""

    def fit(self, d, seed=SEED):
        self.mu, self.sd = d[NUM].mean().to_numpy(), d[NUM].std(ddof=0).to_numpy()
        self.levels = [(c, lv) for c in CAT for lv in sorted(d[c].unique())]
        self.share = np.array([(d[c] == lv).mean() for c, lv in self.levels])
        m = self.matrix(d)
        eig = np.sort(np.linalg.eigvalsh(np.cov(m, rowvar=False)))[::-1]
        rng = np.random.default_rng(seed)
        null = np.array([np.sort(np.linalg.eigvalsh(np.cov(np.column_stack([rng.permutation(c) for c in m.T]), rowvar=False)))[::-1] for _ in range(100)])
        above = eig > np.percentile(null, 95, axis=0)
        self.k = max(1, int(np.argmin(above)) if not above.all() else len(eig))
        self.eig, self.null95 = eig, np.percentile(null, 95, axis=0)
        self.pca = PCA().fit(m)
        return self

    def matrix(self, d):
        num = (d[NUM].to_numpy(float) - self.mu) / self.sd
        ind = np.column_stack([(d[c] == lv).to_numpy(float) for c, lv in self.levels])
        return np.column_stack([num, (ind - self.share) / np.sqrt(self.share)])

    def transform(self, d, k=None):
        return self.pca.transform(self.matrix(d))[:, :(k or self.k)]


def gower(d):
    """Gower distance on the selected features: 0 if equal / range-scaled difference for numbers, averaged over the features."""
    n = len(d)
    out = np.zeros((n, n))
    for c in SEL:
        v = d[c].to_numpy()
        if c in NUM:
            v = v.astype(float)
            out += np.abs(v[:, None] - v[None, :]) / (v.max() - v.min())
        else:
            out += (v[:, None] != v[None, :])
    return out / len(SEL)


# ---------- PCA and FAMD on the training set ----------
dm = Dummy().fit(tr)
z_tr, z_te = dm.transform(tr), dm.transform(te)
pca = PCA().fit(z_tr)
k_pa, eig, cut = parallel_analysis(z_tr, np.random.default_rng(SEED), reps=200)
cum = np.cumsum(pca.explained_variance_ratio_)
famd = FAMD().fit(tr)
famd_var = famd.pca.explained_variance_ratio_
rules = pd.DataFrame([
    {"method": "PCA (z-scored dummies)", "rule": "80% of variance", "components": int(np.argmax(cum >= 0.8)) + 1},
    {"method": "PCA (z-scored dummies)", "rule": "Kaiser (eigenvalue > 1)", "components": int((eig > 1).sum())},
    {"method": "PCA (z-scored dummies)", "rule": "parallel analysis", "components": k_pa},
    {"method": "FAMD", "rule": "80% of variance", "components": int(np.argmax(np.cumsum(famd_var) >= 0.8)) + 1},
    {"method": "FAMD", "rule": "parallel analysis", "components": famd.k}])
rules.to_csv(TABLES / "6i_rules.csv", index=False)
load = pd.DataFrame(pca.components_[:k_pa].T * np.sqrt(eig[:k_pa]), index=dm.cols, columns=[f"PC{i + 1}" for i in range(k_pa)])
load.round(3).to_csv(TABLES / "6i_pca_loadings.csv")
pd.DataFrame({"component": np.arange(1, len(eig) + 1), "PCA eigenvalue": eig, "PCA parallel 95th": cut, "PCA cumulative share": cum}).round(4).to_csv(TABLES / "6i_pca_variance.csv", index=False)
pd.DataFrame({"component": np.arange(1, len(famd.eig) + 1), "FAMD eigenvalue": famd.eig, "FAMD parallel 95th": famd.null95,
              "FAMD cumulative share": np.cumsum(famd.pca.explained_variance_ratio_[:len(famd.eig)])}).round(4).to_csv(TABLES / "6i_famd_variance.csv", index=False)
p_tr, f_tr = pca.transform(z_tr), famd.transform(tr, k=2)

# ---------- LDA ----------
lda = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(z_tr, y)
ld1 = lda.decision_function(z_tr)
lda_coef = pd.DataFrame({"column": dm.cols, "LDA coefficient (z-scored column)": lda.coef_[0]}).sort_values("LDA coefficient (z-scored column)")
lda_coef.round(3).to_csv(TABLES / "6i_lda_coefficients.csv", index=False)

# ---------- model-input check: CV with everything refitted in each training fold ----------
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)
res = {k: [] for k in ["logistic on all 13 columns", "PCA (parallel analysis)", "PCA, first 2", "FAMD (parallel analysis)", "FAMD, first 2", "LDA (one axis)"]}
ks = {"PCA": [], "FAMD": []}
for a, b in cv.split(tr, y):
    da, db = tr.iloc[a].reset_index(drop=True), tr.iloc[b].reset_index(drop=True)
    ya, yb = y[a], y[b]
    m = Dummy().fit(da); za, zb = m.transform(da), m.transform(db)
    res["logistic on all 13 columns"].append(roc_auc_score(yb, LogisticRegression(max_iter=3000).fit(za, ya).decision_function(zb)))
    pc = PCA().fit(za); kk, _, _ = parallel_analysis(za, np.random.default_rng(SEED), reps=100); kk = max(kk, 1); ks["PCA"].append(kk)
    for lab, k in [("PCA (parallel analysis)", kk), ("PCA, first 2", 2)]:
        res[lab].append(roc_auc_score(yb, LogisticRegression(max_iter=3000).fit(pc.transform(za)[:, :k], ya).decision_function(pc.transform(zb)[:, :k])))
    fm = FAMD().fit(da); ks["FAMD"].append(fm.k)
    for lab, k in [("FAMD (parallel analysis)", fm.k), ("FAMD, first 2", 2)]:
        res[lab].append(roc_auc_score(yb, LogisticRegression(max_iter=3000).fit(fm.transform(da, k), ya).decision_function(fm.transform(db, k))))
    res["LDA (one axis)"].append(roc_auc_score(yb, LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(za, ya).decision_function(zb)))
models = pd.DataFrame([{"model input": k, "CV AUC (training, 15 folds)": np.mean(v), "SD": np.std(v)} for k, v in res.items()])
models["components kept (mean over folds)"] = [np.nan, np.mean(ks["PCA"]), 2, np.mean(ks["FAMD"]), 2, 1]
models.round(4).to_csv(TABLES / "6i_models.csv", index=False)

# ---------- t-SNE and UMAP on the Gower distance ----------
G = gower(tr)
rows, embeds = [], {}
for perp in [5, 15, 30, 50]:
    ts = TSNE(n_components=2, perplexity=perp, metric="precomputed", init="random", random_state=SEED, max_iter=1000)
    e = ts.fit_transform(G)
    embeds[("t-SNE", f"perplexity {perp}")] = e
    rows.append({"method": "t-SNE", "setting": f"perplexity {perp}", "trustworthiness (k=10)": trustworthiness(G, e, n_neighbors=10, metric="precomputed"),
                 "KL divergence": ts.kl_divergence_, "silhouette (injury)": silhouette_score(e, y)})
for nn in [5, 15, 50]:
    for md in [0.0, 0.1, 0.5]:
        e = umap.UMAP(n_neighbors=nn, min_dist=md, metric="precomputed", random_state=SEED).fit_transform(G)
        embeds[("UMAP", f"n_neighbors {nn}, min_dist {md}")] = e
        rows.append({"method": "UMAP", "setting": f"n_neighbors {nn}, min_dist {md}", "trustworthiness (k=10)": trustworthiness(G, e, n_neighbors=10, metric="precomputed"),
                     "KL divergence": np.nan, "silhouette (injury)": silhouette_score(e, y)})
# PCA and FAMD maps for comparison, same measure
for nm, e in [("PCA (first 2)", p_tr[:, :2]), ("FAMD (first 2)", f_tr)]:
    rows.append({"method": nm, "setting": "2 components", "trustworthiness (k=10)": trustworthiness(G, e, n_neighbors=10, metric="precomputed"),
                 "KL divergence": np.nan, "silhouette (injury)": silhouette_score(e, y)})
emb = pd.DataFrame(rows)
emb.round(4).to_csv(TABLES / "6i_embeddings.csv", index=False)
pd.DataFrame([{"records": len(tr), "distinct profiles": len(tr[SEL].drop_duplicates()), "features": ", ".join(SEL)}]).to_csv(TABLES / "6i_facts.csv", index=False)
test_check = pd.DataFrame([{"PCA components, test records": z_te.shape[0], "PCA test PC1 mean": pca.transform(z_te)[:, 0].mean(), "FAMD test dim 1 mean": famd.transform(te, 1).mean(),
                            "LDA test axis mean": lda.decision_function(z_te).mean(), "train PC1 mean": p_tr[:, 0].mean()}])
test_check.round(3).to_csv(TABLES / "6i_test_projection.csv", index=False)


# ---------- figures ----------
CMAP = LinearSegmentedColormap.from_list("inj", ["#d4d4d4", ORANGE])


def scatter(ax, e, title):
    """One dot per distinct spot: size = number of records there, colour = share injured there (identical records overlap)."""
    g = pd.DataFrame({"x": e[:, 0].round(3), "y": e[:, 1].round(3), "inj": y}).groupby(["x", "y"]).agg(n=("inj", "size"), share=("inj", "mean")).reset_index()
    g = g.sort_values("share")
    ax.scatter(g.x, g.y, s=6 + 14 * np.sqrt(g.n), c=g.share, cmap=CMAP, vmin=0, vmax=0.5, edgecolors="none", alpha=0.9)
    ax.set_title(title, fontsize=9)


fig, axes = plt.subplots(2, 3, figsize=(13, 7.4))
axes[0][0].plot(range(1, len(eig) + 1), eig, "o-", color="k", ms=4, label="eigenvalue"); axes[0][0].plot(range(1, len(eig) + 1), cut, "--", color=GREY, label="parallel analysis 95th")
axes[0][0].axhline(1, color=GREY, lw=0.8); axes[0][0].set_title(f"PCA scree: parallel analysis keeps {k_pa}"); axes[0][0].set_xlabel("component"); axes[0][0].legend(frameon=False, fontsize=8)
axes[1][0].plot(range(1, len(famd.eig) + 1), famd.eig, "o-", color="k", ms=4); axes[1][0].plot(range(1, len(famd.eig) + 1), famd.null95, "--", color=GREY)
axes[1][0].set_title(f"FAMD scree: parallel analysis keeps {famd.k}"); axes[1][0].set_xlabel("component")
scatter(axes[0][1], p_tr[:, :2], f"PCA: PC1 ({pca.explained_variance_ratio_[0]:.0%}) and PC2 ({pca.explained_variance_ratio_[1]:.0%})")
scatter(axes[1][1], f_tr, f"FAMD: dim 1 ({famd_var[0]:.0%}) and dim 2 ({famd_var[1]:.0%})")
top = load["PC1"].abs().sort_values().tail(7).index
axes[0][2].barh(range(len(top)), load.loc[top, "PC1"], color="#666666"); axes[0][2].set_yticks(range(len(top))); axes[0][2].set_yticklabels(top, fontsize=7.5); axes[0][2].axvline(0, color="k", lw=0.8); axes[0][2].set_title("What PC1 measures (loadings)")
for lab, col in [(0, GREY), (1, ORANGE)]:
    axes[1][2].hist(ld1[y == lab], bins=30, density=True, alpha=0.7, color=col, label="injured" if lab else "not injured")
axes[1][2].set_title(f"LDA: the single axis (CV AUC {models.iloc[5, 1]:.2f})"); axes[1][2].set_xlabel("LDA score"); axes[1][2].legend(frameon=False, fontsize=8)
fig.suptitle("PCA, FAMD and LDA on the training records (dot size = records, orange = share injured)")
fig.tight_layout(); fig.savefig(FIGS / "6i_pca_famd_lda.png", dpi=150); plt.close(fig)


def key(fig):
    """Colour key on the right: from not injured to injured."""
    bar = fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(0, 0.5), CMAP), cax=fig.add_axes((0.82, 0.2, 0.025, 0.6)),
                       extend="max")
    bar.set_ticks([0, 0.25, 0.5], labels=["not\ninjured", "25%\ninjured", "50% or\nmore"])


def grid(method, fname, ncol, size, folder=FIGS):
    items = [(k, v) for k, v in embeds.items() if k[0] == method]
    nrow = int(np.ceil(len(items) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=size)
    for ax, ((_, s), e) in zip(np.ravel(axes), items):
        t = float(emb[(emb.method == method) & (emb.setting == s)]["trustworthiness (k=10)"].iloc[0])
        scatter(ax, e, f"{method}, {s}\ntrustworthiness {t:.3f}"); ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(rect=(0, 0, 0.8, 1))
    key(fig)
    fig.savefig(folder / fname, dpi=220); plt.close(fig)


def pca_map(folder):
    t = float(emb[emb.method == "PCA (first 2)"]["trustworthiness (k=10)"].iloc[0])
    fig, ax = plt.subplots(figsize=(5, 3.2))
    scatter(ax, p_tr[:, :2], f"PCA, 2 components\ntrustworthiness {t:.3f}")
    ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.0%})"); ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.0%})")
    fig.tight_layout(rect=(0, 0, 0.8, 1))
    key(fig)
    fig.savefig(folder / "r_pca.png", dpi=220); plt.close(fig)


REPORT = FIGS.parents[2] / "report" / "figures"
grid("t-SNE", "6i_tsne.png", 2, (6, 5))
grid("t-SNE", "r_dimred.png", 2, (6, 5), REPORT)
grid("UMAP", "6i_umap.png", 3, (11, 9))
pca_map(REPORT)
pd.set_option("display.width", 230, "display.max_columns", 30)
print(pd.read_csv(TABLES / "6i_facts.csv").to_string(index=False)); print(rules.to_string(index=False)); print(models.round(3).to_string(index=False))
print(emb.round(3).to_string(index=False)); print(lda_coef.round(2).to_string(index=False)); print(test_check.to_string(index=False))
